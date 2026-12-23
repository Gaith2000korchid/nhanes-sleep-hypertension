# Phase 8: sensitivity analyses, nonlinear Wald test and standardized margins.
source("analysis/survey_regression.R")
read_cohort <- function(path) {
  raw <- read.csv(path,stringsAsFactors=FALSE,check.names=FALSE,na.strings="")
  flags <- c("design_eligible","primary_complete_case","extended_complete_case",
             "continuous_domain","weekend_complete_case","two_pair_domain",
             "exclude_pregnancy_domain","zero_inclusive_domain","m0_available","m1_available")
  for (name in flags) {
    stopifnot(all(raw[[name]] %in% c(TRUE,FALSE,"True","False")))
    raw[[name]] <- raw[[name]] %in% c(TRUE,"True")
  }
  for (name in names(factor_levels))
    raw[[name]] <- factor(raw[[name]],levels=factor_levels[[name]])
  raw$sleep_weekend_category <- factor(raw$sleep_weekend_category,
                                      levels=factor_levels$sleep_weekday_category)
  raw
}
fit_checked <- function(d,formula) {
  warns <- character()
  fit <- withCallingHandlers(
    svyglm(formula,design=d,family=quasibinomial(),na.action=na.fail,
           control=glm.control(epsilon=1e-10,maxit=100)),
    warning=function(w) {warns <<- c(warns,conditionMessage(w)); invokeRestart("muffleWarning")})
  stopifnot(fit$converged,fit$rank==length(coef(fit)),
            all(is.finite(coef(fit))),all(is.finite(vcov(fit))),
            all(diag(vcov(fit))>0),nobs(fit)==nrow(d$variables),
            all(fitted(fit)>0 & fitted(fit)<1),length(warns)==0)
  fit
}
# Joint Taylor influence of the weighted covariate distribution and model coefficients.
predictive_margins <- function(full,mask,fit,exposure) {
  d <- full[mask,]
  X <- model.matrix(fit); y <- model.response(model.frame(fit))
  w <- weights(d); mu <- fitted(fit); b <- coef(fit)
  H <- crossprod(X,X*(w*mu*(1-mu)))
  score <- X*(w*(y-mu))
  influence <- matrix(0,nrow(full$variables),3)
  values <- numeric(3)
  groups <- c("reference","short","long")
  for (i in seq_along(groups)) {
    new <- d$variables
    new[[exposure]] <- factor(rep(groups[i],nrow(new)),levels=groups)
    xx <- model.matrix(delete.response(terms(fit)),new,
                       contrasts.arg=fit$contrasts,xlev=fit$xlevels)
    stopifnot(identical(colnames(xx),names(b)))
    p <- plogis(drop(xx%*%b))
    values[i] <- sum(w*p)/sum(w)
    gradient <- colSums(xx*(w*p*(1-p)))/sum(w)
    influence[mask,i] <- (w*(p-values[i])/sum(w)+drop(score%*%solve(H,gradient)))/w
  }
  # svytotal multiplies by sampling weights, so store unweighted linearized variables.
  colnames(influence) <- paste0("pm_",groups)
  for(i in 1:3) full$variables[[colnames(influence)[i]]] <- influence[,i]
  V <- vcov(svytotal(~pm_reference+pm_short+pm_long,full))
  stopifnot(all(diag(V)>0),min(eigen(V,symmetric=TRUE,only.values=TRUE)$values)>-1e-10)
  df <- degf(d); q <- qt(.975,df); se <- sqrt(diag(V))
  stopifnot(all(values>0 & values<1))
  sl <- se/(values*(1-values))
  rows <- data.frame(kind="prevalence",group=groups,n=nrow(d$variables),
    estimate=values,se=unname(se),lower=unname(plogis(qlogis(values)-q*sl)),
    upper=unname(plogis(qlogis(values)+q*sl)),p=NA_real_,df=df)
  for(i in 2:3) {
    L <- rep(0,3); L[1] <- -1; L[i] <- 1
    v <- sum(L*values); s <- sqrt(drop(L%*%V%*%L))
    rows <- rbind(rows,data.frame(kind="difference",group=groups[i],n=nrow(d$variables),
      estimate=v,se=s,lower=v-q*s,upper=v+q*s,p=2*pt(-abs(v/s),df),df=df))
  }
  list(rows=rows,covariance=V)
}
natural_terms <- function(x,knots) {
  a <- knots[1]; k1 <- knots[2]; k2 <- knots[3]; z <- knots[4]
  stopifnot(all(diff(knots)>0))
  d <- function(k) (pmax(x-k,0)^3-pmax(x-z,0)^3)/(z-k)
  data.frame(linear=(x-a)/(z-a),nonlinear1=(d(a)-d(k2))/(z-a)^2,
             nonlinear2=(d(k1)-d(k2))/(z-a)^2)
}
nonlinear <- function(d) {
  x <- d$variables$sleep_weekday_hours
  knots <- c(min(x),quantile(x,c(1/3,2/3),names=FALSE),max(x))
  terms <- natural_terms(x,knots)
  for(name in names(terms)) d$variables[[name]] <- terms[[name]]
  f <- fit_checked(d,as.formula(paste("hypertension_130_80 ~ linear+nonlinear1+nonlinear2+",adjust)))
  ref <- fit_checked(d,as.formula(paste("hypertension_130_80 ~ splines::ns(sleep_weekday_hours,df=3)+",adjust)))
  delta <- max(abs(fitted(f)-fitted(ref))); stopifnot(delta<1e-7)
  ii <- c("nonlinear1","nonlinear2")
  b <- coef(f)[ii]; V <- vcov(f)[ii,ii]; F <- drop(t(b)%*%solve(V,b))/2
  df <- degf(d); rd <- f$df.residual
  data.frame(n=nrow(d$variables),F=F,numerator_df=2,design_df=df,residual_df=rd,
    p=pf(F,2,df,lower.tail=FALSE),residual_p=if(rd>0) pf(F,2,rd,lower.tail=FALSE) else NA_real_,
    max_fitted_difference=delta,knot1=knots[2],knot2=knots[3])
}
run_sensitivity <- function(path,out) {
  full <- design(read_cohort(path)); v <- full$variables
  stopifnot(nrow(v)==8704,degf(full)==15)
  p <- v$primary_complete_case; e <- v$extended_complete_case
  both <- p & v$weekend_complete_case
  stopifnot(sum(p)==4315,sum(e)==4262)
  wd <- "sleep_weekday_category"; we <- "sleep_weekend_category"
  ht <- "hypertension_130_80"; m2 <- paste("+",adjust)
  variants <- list(
    primary=list(p,wd,ht,m2,"M2"),
    threshold_140_90=list(p,wd,"hypertension_140_90",m2,"M2"),
    first_three=list(p & !is.na(v$hypertension_first3),wd,"hypertension_first3",m2,"M2"),
    two_pairs=list(v$two_pair_domain,wd,ht,m2,"M2"),
    zero_diastolic=list(v$zero_inclusive_domain,wd,"hypertension_zero_inclusive",m2,"M2"),
    zero_diastolic_common=list(p,wd,"hypertension_zero_inclusive",m2,"M2"),
    exclude_pregnancy=list(v$exclude_pregnancy_domain,wd,ht,m2,"M2"),
    weekend=list(v$weekend_complete_case,we,ht,m2,"M2"),
    weekday_common=list(both,wd,ht,m2,"M2"),
    weekend_common=list(both,we,ht,m2,"M2"),
    M0_complete=list(p,wd,ht,"","M0"),
    M0_available=list(v$m0_available,wd,ht,"","M0"),
    M1_complete=list(p,wd,ht,"+ age + sex","M1"),
    M1_available=list(v$m1_available,wd,ht,"+ age + sex","M1"),
    M2_extended=list(e,wd,ht,m2,"M2"),
    M3_extended=list(e,wd,ht,paste(m2,"+ bmi + smoking"),"M3"))
  allrows <- list(); diagnostics <- list()
  for(name in names(variants)) {
    spec <- variants[[name]]; mask <- spec[[1]]
    stopifnot(!anyNA(mask),sum(mask)>0)
    d <- full[mask,]
    fit <- fit_checked(d,as.formula(paste(spec[[3]],"~",spec[[2]],spec[[4]])))
    b <- coef(fit); V <- vcov(fit); df <- degf(d); rd <- fit$df.residual
    y <- model.response(model.frame(fit))
    ix <- match(paste0(spec[[2]],c("short","long")),names(b))
    stopifnot(!anyNA(ix),df==15)
    bb <- b[ix]; VV <- V[ix,ix,drop=FALSE]; F <- drop(t(bb)%*%solve(VV,bb))/2
    flag <- if(rd<=0 || qr(V,tol=1e-9)$rank<length(b)) "limited_design_information" else
            if(rd<=3) "low_residual_df" else "ok"
    diagnostics[[name]] <- data.frame(variant=name,model=spec[[5]],n=length(y),
      events=sum(y),design_df=df,residual_df=rd,rank=fit$rank,
      covariance_rank=qr(V,tol=1e-9)$rank,iterations=fit$iter,
      min_fitted=min(fitted(fit)),max_fitted=max(fitted(fit)),flag=flag,
      global_F=F,global_p=pf(F,2,df,lower.tail=FALSE),
      global_residual_p=if(rd>0) pf(F,2,rd,lower.tail=FALSE) else NA_real_)
    allrows[[name]] <- do.call(rbind,lapply(seq_along(ix),function(i) {
      L <- rep(0,length(b)); L[ix[i]] <- 1
      z <- contrast(b,V,L,df)
      r <- if(rd>0) contrast(b,V,L,rd) else rep(NA_real_,6)
      data.frame(variant=name,model=spec[[5]],exposure=spec[[2]],outcome=spec[[3]],
        group=c("short","long")[i],n=length(y),events=sum(y),
        group_n=sum(d$variables[[spec[[2]]]]==c("short","long")[i]),
        reference_n=sum(d$variables[[spec[[2]]]]=="reference"),
        log_or=unname(z[1]),se=unname(z[2]),or=unname(z[3]),
        lower=unname(z[4]),upper=unname(z[5]),p=unname(z[6]),
        residual_lower=unname(r[4]),residual_upper=unname(r[5]),residual_p=unname(r[6]))
    }))
    if(name=="primary") pm <- predictive_margins(full,mask,fit,wd)
  }
  sel <- full[v$m0_available,]
  sel$variables$selected <- as.numeric(sel$variables$primary_complete_case)
  selection <- do.call(rbind,lapply(c("available","complete","excluded"),function(g) {
    dd <- if(g=="available") sel else sel[sel$variables$selected==(g=="complete"),]
    a <- svymean(~age,dd); h <- svymean(~hypertension_130_80,dd)
    data.frame(group=g,n=nrow(dd$variables),mean_age=unname(coef(a)),age_se=unname(SE(a)),
      hypertension=unname(coef(h)),hypertension_se=unname(SE(h)),
      weighted_total=sum(weights(dd)))
  }))
  dir.create(out,recursive=TRUE,showWarnings=FALSE)
  save <- function(x,n) write.csv(x,file.path(out,n),row.names=FALSE,na="")
  save(do.call(rbind,allrows),"sensitivity.csv"); save(do.call(rbind,diagnostics),"diagnostics.csv")
  save(nonlinear(full[v$continuous_domain,]),"nonlinearity.csv")
  save(pm$rows,"margins.csv")
  save(data.frame(group=rownames(pm$covariance),pm$covariance,check.names=FALSE),"margin_covariance.csv")
  save(selection,"selection.csv")
}
test_sensitivity <- function() {
  raw <- data.frame(SEQN=1:12,design_eligible=TRUE,WTMEC2YR=rep(1,12),
    SDMVSTRA=rep(c(1,2),each=6),SDMVPSU=rep(rep(c(1,2),each=3),2),
    group=factor(rep(c("reference","short","long"),4),levels=c("reference","short","long")),
    y=c(0,0,1,1,1,0,0,1,1,1,0,0))
  full <- design(raw)
  fit <- fit_checked(full,y~group)
  pm <- predictive_margins(full,rep(TRUE,12),fit,"group")
  for(i in 1:3) {
    est <- svymean(~y,full[raw$group==levels(raw$group)[i],])
    stopifnot(abs(pm$rows$estimate[i]-coef(est))<1e-8,abs(pm$rows$se[i]-SE(est))<1e-8)
  }
  b <- as.matrix(natural_terms(c(1,2,3,13.5,14.5,15.5),c(3,7,8,13.5)))
  stopifnot(max(abs(b[3,]-2*b[2,]+b[1,]))<1e-12,max(abs(b[6,]-2*b[5,]+b[4,]))<1e-12)
  cat("R sensitivity known-answer checks passed\n")
}
args <- commandArgs(trailingOnly=TRUE)
if(identical(args,"--self-test")) test_sensitivity() else {
  stopifnot(length(args)==2); run_sensitivity(args[1],args[2])
}
