# Targeted literature review

Reviewed 2026-12-22. This is a focused background review, not a systematic review or meta-analysis. Sources were selected for comparable exposure, outcome, survey design and methodological relevance; abstracts and official documentation were consulted.

| Reference | Relevance | Limitation for comparison |
|---|---|---|
| [Sleep Duration and Hypertension: Analysis of >700,000 Adults by Age and Sex (2018), PMID 29852916](https://pubmed.ncbi.nlm.nih.gov/29852916/) | Large US survey analysis found higher odds at short durations and some long durations; motivates nonlinear sensitivity analysis. | BRFSS/NHIS, self-reported hypertension, distinct sleep measurement. |
| [Relationship between Sleep and Hypertension: Findings from the NHANES (2007–2014) (2021), PMID 34360157](https://pubmed.ncbi.nlm.nih.gov/34360157/) | Weighted logistic regression in 12,166 adults aged 30–79; direct methodological precedent. | Earlier cycles and different eligibility criteria. |
| [Sleep and risk of hypertension in general American adults: NHANES (2015–2018) (2022), PMID 36129105](https://pubmed.ncbi.nlm.nih.gov/36129105/) | 7,426 adults; short sleep OR 1.25 (95% CI 1.02–1.54); relevant comparison. | Overlapping cycle, different exposure set and potential outcome/covariate differences; not independent replication. |
| [Factors associated with habitual sleep duration in US adults with hypertension (2022), PMID 34991527](https://pubmed.ncbi.nlm.nih.gov/34991527/) | Uses <7, 7–9 and >9 hours with survey weights. | Restricted to participants with hypertension; different outcome/question. |
| [NCHS Data Brief 364 (April 2020)](https://www.cdc.gov/nchs/products/databriefs/db364.htm) | Official same-cycle prevalence reference: crude 48.2%, age-standardized 45.4%, threshold 130/80 or current medication. | Nonpregnant adults 18+, up to three readings, standardized to 2000 US population; not identical to primary 20+ domain. |

## Implications

- Primary directional hypothesis: higher prevalence odds in short sleepers versus 7–9 hours. Long sleep and nonlinear shape are secondary/exploratory; no result is assumed.
- Survey weights, strata and PSUs are essential; use domain analysis rather than deleting records before design creation.
- The primary project contribution is a transparent reproducible workflow, not a novel clinical finding or causal identification.
- Compare the benchmark in a separate domain with age >=18, exclusion of known pregnancies, and the first three usable readings; public pregnancy status is limited to females aged 20–44, so exact reproduction of the published 5,199-person nonpregnant sample is not guaranteed. Report discrepancies without tuning to the published value.
- Keep crude and age-standardized prevalence distinct. The official estimates are external references, not pipeline results.
