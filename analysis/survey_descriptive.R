# Phase 5: Taylor-linearized descriptive statistics; no regression.
suppressPackageStartupMessages(library(survey))
options(survey.lonely.psu="fail", survey.adjust.domain.lonely=FALSE, digits=17)
standard_counts <- c(85671,72816,45364)
standard_weights <- standard_counts / sum(standard_counts)

make_design <- function(raw) {
  eligible <- raw[raw$design_eligible, , drop=FALSE]
  stopifnot(all(is.finite(eligible$WTMEC2YR)), all(eligible$WTMEC2YR>0),
            !anyDuplicated(eligible$SEQN))
  svydesign(ids=~SDMVPSU, strata=~SDMVSTRA, weights=~WTMEC2YR,
            nest=TRUE, data=eligible)
}
# Full-design indicator domain. Never reconstruct the design from complete cases.
domain <- function(des, mask) {
  stopifnot(length(mask)==nrow(des$variables), !anyNA(mask), any(mask))
  des[mask, ]
}
estimate <- function(des, mask, variable, level="", kind="mean", section, group) {
  x <- des$variables[[variable]]
  available <- if (is.character(x)) !is.na(x) & x!="unknown" else is.finite(x)
  d <- domain(des, mask & available)
  z <- d$variables[[variable]]
  if (kind=="proportion" && nzchar(level)) z <- as.numeric(z==level)
  stopifnot(is.numeric(z), all(is.finite(z)))
  if (kind=="proportion") stopifnot(all(z %in% c(0,1)))
  d$variables$analysis_value <- z
  fit <- svymean(~analysis_value,d)
  p <- unname(coef(fit)[1]); se <- unname(SE(fit)[1])
  n <- length(z); df <- degf(d)
  if (df<=0 || !is.finite(se)) stop("Non-estimable variance")
  critical <- qt(.975,df)
  eff <- NA_real_; events <- NA_integer_; flag <- "ok"
  if (kind=="proportion") {
    events <- sum(z==1)
    if (p<=0 || p>=1 || se<=0) {
      lo <- hi <- NA_real_; flag <- "boundary_or_zero_variance"
    } else {
      eff <- min(n,p*(1-p)/se^2)
      lo <- plogis(qlogis(p)-critical*se/(p*(1-p)))
      hi <- plogis(qlogis(p)+critical*se/(p*(1-p)))
      if (n<30 || eff<30 || events<10 || n-events<10) flag <- "small_or_low_effective_n"
    }
  } else {
    lo <- p-critical*se; hi <- p+critical*se
    if (n<30) flag <- "small_n"
  }
  if (flag!="ok") p <- se <- lo <- hi <- NA_real_
  data.frame(section=section,group=group,variable=variable,level=level,kind=kind,
             n=n,missing=sum(mask)-n,events=events,estimate=p,se=se,lower=lo,upper=hi,
             df=df,effective_n=eff,flag=flag)
}
standardize <- function(des, mask, variable="hypertension_first3") {
  # Joint Taylor variance: weighted sum of ratio influence functions on FULL design.
  raw <- des$variables; y <- raw[[variable]]
  agegroup <- cut(raw$age,c(17,39,59,Inf),labels=FALSE)
  w <- weights(des)
  p <- numeric(3); influence <- numeric(nrow(raw))
  for (j in 1:3) {
    take <- which(mask & !is.na(agegroup) & agegroup==j)
    stopifnot(length(take)>=30,all(y[take] %in% c(0,1)))
    total <- sum(w[take]); p[j] <- sum(w[take]*y[take])/total
    influence[take] <- standard_weights[j]*(y[take]-p[j])/total
  }
  des$variables$standard_influence <- influence
  se <- unname(SE(svytotal(~standard_influence,des))[1])
  value <- sum(standard_weights*p); df <- degf(domain(des,mask))
  stopifnot(value>0,value<1,se>0,df>0)
  cval <- qt(.975,df)*se/(value*(1-value))
  data.frame(section="benchmark",group="age_standardized",variable=variable,
             level="",kind="standardized",n=sum(mask),missing=0,events=NA_integer_,
             estimate=value,se=se,lower=plogis(qlogis(value)-cval),
             upper=plogis(qlogis(value)+cval),df=df,effective_n=NA_real_,
             flag="ok")
}
run_analysis <- function(path,out) {
  raw <- read.csv(path,stringsAsFactors=FALSE,check.names=FALSE,na.strings=c(""))
  # Python CSV uses True/False; R read.csv can infer logical or character.
  flags <- c("design_eligible","primary_complete_case","extended_complete_case",
             "outcome_domain","benchmark_domain","adult_domain")
  for (name in flags) {
    stopifnot(all(raw[[name]] %in% c(TRUE,FALSE,"True","False")))
    raw[[name]] <- raw[[name]] %in% c(TRUE,"True")
  }
  stopifnot(nrow(raw)==9254)
  des <- make_design(raw); d <- des$variables
  stopifnot(nrow(d)==8704,degf(des)==15,sum(d$primary_complete_case)==4315,
            sum(d$benchmark_domain)==5169,sum(d$extended_complete_case)==4262)
  groups <- c("overall","short","reference","long")
  levels <- list(sex=c("male","female"),
    race=c("mexican_american","other_hispanic","non_hispanic_white",
           "non_hispanic_black","non_hispanic_asian","other_multiracial"),
    education=c("high_school_or_below","some_college","college_graduate"),
    smoking=c("never","former","current"))
  rows <- list()
  add <- function(...) rows[[length(rows)+1L]] <<- estimate(des,...)
  for (g in groups) {
    mask <- d$primary_complete_case & (g=="overall" | d$sleep_weekday_category==g)
    for (v in c("age","income_ratio","bmi","mean_sbp","mean_dbp"))
      add(mask,v,section="table1",group=g)
    for (v in names(levels)) for (l in levels[[v]])
      add(mask,v,l,"proportion","table1",g)
    add(mask,"antihypertensive","","proportion","table1",g)
    add(mask,"hypertension_130_80","","proportion","prevalence",g)
  }
  add(d$outcome_domain,"hypertension_130_80","","proportion","prevalence","adults20_available")
  add(d$extended_complete_case,"hypertension_130_80","","proportion","prevalence","extended")
  add(d$benchmark_domain,"hypertension_first3","","proportion","benchmark","crude")
  agegroup <- cut(d$age,c(17,39,59,Inf),labels=FALSE)
  for (j in 1:3)
    add(d$benchmark_domain & !is.na(agegroup) & agegroup==j,
        "hypertension_first3","","proportion","benchmark",c("age18_39","age40_59","age60plus")[j])
  rows[[length(rows)+1L]] <- standardize(des,d$benchmark_domain)
  result <- do.call(rbind,rows)
  dir.create(out,recursive=TRUE,showWarnings=FALSE)
  write.csv(result,file.path(out,"estimates.csv"),row.names=FALSE,na="")
  writeLines(c(paste("R",getRversion()),paste("survey",packageVersion("survey")),
    paste("design N",nrow(d)),paste("design df",degf(des)),
    paste("standard counts",paste(standard_counts,collapse=",")),
    capture.output(sessionInfo())),file.path(out,"r_session.txt"))
}
self_test <- function() {
  raw <- data.frame(SEQN=1:4,design_eligible=TRUE,WTMEC2YR=1,
    SDMVSTRA=c(1,1,2,2),SDMVPSU=c(1,2,1,2),y=c(0,1,0,1))
  des <- make_design(raw)
  fit <- svymean(~y,des)
  stopifnot(degf(des)==2,abs(coef(fit)-.5)<1e-12,abs(SE(fit)-sqrt(.125))<1e-12)
  sub <- domain(des,c(TRUE,TRUE,TRUE,FALSE))
  stopifnot(abs(coef(svymean(~y,sub))-1/3)<1e-12)
  stopifnot(abs(sum(standard_weights)-1)<1e-12)
  cat("R survey known-answer checks passed\n")
}
args <- commandArgs(trailingOnly=TRUE)
if (identical(args,"--self-test")) self_test() else {
  stopifnot(length(args)==2)
  run_analysis(args[1],args[2])
}
