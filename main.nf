nextflow.enable.dsl=2

// Each stage receives the exact source/config/reference inputs through channels.
// Individual-level intermediates remain in the private task work directories.
process ACQUIRE {
    input:
    path src
    path configs
    path evidence
    path 'seed'
    val acquisition_mode

    output:
    path 'raw', emit: raw
    path 'source_manifest.json', emit: manifest

    script:
    def acquire = acquisition_mode == 'offline' ?
        'python -m nhanes_sleep.cache_guard seed; cp -a seed/. raw/; offline=--offline' : 'offline=""'
    """
    export PYTHONPATH="\$PWD/src"
    mkdir -p raw
    ${acquire}
    python -m nhanes_sleep.cli ingest --raw-dir raw --manifest source_manifest.json \
        --reference-manifest evidence/nhanes_2017_2018_manifest.json \$offline
    """
}

process QUALITY {
    input:
    path src
    path configs
    path evidence
    path raw

    output:
    path 'merged_raw.csv', emit: merged
    path 'data_quality.json', emit: quality
    path 'data_quality.md', emit: markdown

    script:
    '''
    export PYTHONPATH="$PWD/src"
    mkdir -p docs
    ln -s ../evidence docs/evidence
    python -m nhanes_sleep.cli quality --raw-dir raw --output merged_raw.csv \
        --report data_quality.json --markdown data_quality.md
    cmp data_quality.json evidence/phase3_data_quality.json
    '''
}

process COHORT {
    input:
    path src
    path configs
    path evidence
    path merged
    path quality

    output:
    path 'cohort.csv', emit: cohort
    path 'cohort.json', emit: metadata
    path 'cohort.md', emit: markdown

    script:
    '''
    export PYTHONPATH="$PWD/src"
    mkdir -p docs
    ln -s ../evidence docs/evidence
    python -m nhanes_sleep.cli cohort --input merged_raw.csv --quality-reference data_quality.json \
        --output cohort.csv --report cohort.json --markdown cohort.md
    cmp cohort.json evidence/phase4_cohort.json
    '''
}

process DESCRIBE {
    input:
    path src
    path configs
    path evidence
    path analysis
    path cohort

    output:
    path 'descriptive'

    script:
    '''
    export PYTHONPATH="$PWD/src"
    mkdir -p docs
    ln -s ../evidence docs/evidence
    Rscript analysis/survey_descriptive.R --self-test
    python -m nhanes_sleep.cli describe --input cohort.csv --out descriptive
    '''
}

process REGRESS {
    input:
    path src
    path configs
    path evidence
    path analysis
    path cohort
    path descriptive

    output:
    path 'regression'

    script:
    '''
    export PYTHONPATH="$PWD/src"
    mkdir -p docs
    ln -s ../evidence docs/evidence
    test -s descriptive/verification.json
    Rscript analysis/survey_regression.R --self-test
    python -m nhanes_sleep.cli regress --input cohort.csv --out regression
    '''
}

process AUDIT {
    input:
    path src
    path evidence
    path analysis
    path cohort
    path regression

    output:
    path 'statistical_audit'

    script:
    '''
    export PYTHONPATH="$PWD/src"
    mkdir -p docs
    ln -s ../evidence docs/evidence
    python -m nhanes_sleep.statistical_audit --input cohort.csv --replay regression \
        --out statistical_audit
    '''
}

process SENSITIVITY {
    input:
    path src
    path evidence
    path analysis
    path cohort
    path statistical_audit

    output:
    path 'sensitivity'

    script:
    '''
    export PYTHONPATH="$PWD/src"
    mkdir -p docs
    ln -s ../evidence docs/evidence
    test -s statistical_audit/audit.json
    Rscript analysis/survey_sensitivity.R --self-test
    python -m nhanes_sleep.sensitivity --input cohort.csv --out sensitivity
    '''
}

process REPORT {
    publishDir params.outdir, mode: 'copy', overwrite: true

    input:
    path src
    path evidence
    path manifest
    path quality
    path quality_md
    path cohort_metadata
    path cohort_md
    path descriptive
    path regression
    path statistical_audit
    path sensitivity

    output:
    path 'publication'

    script:
    '''
    export PYTHONPATH="$PWD/src"
    mkdir -p publication/qc
    cp source_manifest.json data_quality.json data_quality.md cohort.json cohort.md publication/qc/
    cp -r descriptive regression statistical_audit sensitivity publication/
    python -m nhanes_sleep.reporting --live --root publication --out publication/report
    python -m nhanes_sleep.workflow_verify --live publication --reference evidence
    '''
}

workflow {
    def src = Channel.value(file("${projectDir}/src", checkIfExists: true))
    def configs = Channel.value(file("${projectDir}/configs", checkIfExists: true))
    def analysis = Channel.value(file("${projectDir}/analysis", checkIfExists: true))
    def evidence = Channel.value(file("${projectDir}/docs/evidence", checkIfExists: true))
    def seed = Channel.value(file(params.raw_cache ?: "${projectDir}/configs", checkIfExists: true))
    def mode = Channel.value(params.raw_cache ? 'offline' : 'online')

    ACQUIRE(src, configs, evidence, seed, mode)
    QUALITY(src, configs, evidence, ACQUIRE.out.raw)
    COHORT(src, configs, evidence, QUALITY.out.merged, QUALITY.out.quality)
    DESCRIBE(src, configs, evidence, analysis, COHORT.out.cohort)
    REGRESS(src, configs, evidence, analysis, COHORT.out.cohort, DESCRIBE.out)
    AUDIT(src, evidence, analysis, COHORT.out.cohort, REGRESS.out)
    SENSITIVITY(src, evidence, analysis, COHORT.out.cohort, AUDIT.out)
    REPORT(src, evidence, ACQUIRE.out.manifest, QUALITY.out.quality, QUALITY.out.markdown,
           COHORT.out.metadata, COHORT.out.markdown, DESCRIBE.out, REGRESS.out, AUDIT.out,
           SENSITIVITY.out)
}
