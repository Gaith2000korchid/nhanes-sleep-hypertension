# Phase 6: protocol-defined survey-weighted prevalence odds models.
suppressPackageStartupMessages(library(survey))
options(survey.lonely.psu="fail", survey.adjust.domain.lonely=FALSE, digits=17)


factor_levels <- list(
  sleep_weekday_category=c("reference","short","long"),
  sex=c("male","female"),
  race=c("non_hispanic_white","mexican_american","other_hispanic",
         "non_hispanic_black","non_hispanic_asian","other_multiracial"),
  education=c("college_graduate","high_school_or_below","some_college"),
  smoking=c("never","former","current"))
adjust <- "age + sex + education + income_ratio + race"
specs <- list(
  M0=c("primary_complete_case","sleep_weekday_category"),
  M1=c("primary_complete_case","sleep_weekday_category + age + sex"),
  M2=c("primary_complete_case",paste("sleep_weekday_category +",adjust)),
  M2_extended=c("extended_complete_case",paste("sleep_weekday_category +",adjust)),
  M3=c("extended_complete_case",paste("sleep_weekday_category +",adjust,"+ bmi + smoking")),
  M4=c("continuous_domain",paste("splines::ns(sleep_weekday_hours, df=3) +",adjust)))

design <- function(raw) {
  eligible <- raw[raw$design_eligible, ,drop=FALSE]
  stopifnot(all(is.finite(eligible$WTMEC2YR)),all(eligible$WTMEC2YR>0),
            !anyDuplicated(eligible$SEQN))
  svydesign(ids=~SDMVPSU,strata=~SDMVSTRA,weights=~WTMEC2YR,nest=TRUE,data=eligible)
}
contrast <- function(b,V,L,df) {
  value <- drop(L %*% b)
  variance <- drop(L %*% V %*% L)
  stopifnot(is.finite(value),is.finite(variance),variance>=-1e-12)
  se <- sqrt(max(0,variance))
  if (se==0) return(c(log_or=value,se=se,or=exp(value),lower=exp(value),
                       upper=exp(value),p=NA_real_))
  critical <- qt(.975,df)
  c(log_or=value,se=se,or=exp(value),lower=exp(value-critical*se),
    upper=exp(value+critical*se),p=2*pt(-abs(value/se),df))
}
fit_one <- function(full,name,domain_name,rhs) {
  mask <- full$variables[[domain_name]]
  stopifnot(is.logical(mask),!anyNA(mask),any(mask))
  d <- full[mask,]
  f <- as.formula(paste("hypertension_130_80 ~",rhs))
  mf <- model.frame(f,data=d$variables,na.action=na.fail)
  stopifnot(nrow(mf)==sum(mask),all(model.response(mf) %in% c(0,1)))
  warnings <- character()
  fit <- withCallingHandlers(
    svyglm(f,design=d,family=quasibinomial(),na.action=na.fail,
           control=glm.control(epsilon=1e-10,maxit=100)),
    warning=function(w) {warnings <<- c(warnings,conditionMessage(w)); invokeRestart("muffleWarning")})
  b <- coef(fit); V <- vcov(fit); df <- degf(d); rd <- fit$df.residual
  X <- model.matrix(fit); y <- model.response(model.frame(fit))
  w <- weights(d); mu <- fitted(fit)
  stopifnot(length(y)==sum(mask),length(mu)==length(y),fit$converged,
            fit$rank==length(b),all(is.finite(b)),all(is.finite(V)),df>0,
            all(diag(V)>0),all(mu>0 & mu<1))
  # Independent objective check (not survey inference): weighted ordinary GLM.
  check <- glm.fit(X,y,weights=w/mean(w),family=quasibinomial(),
                   control=glm.control(epsilon=1e-10,maxit=100))
  point_diff <- max(abs(check$coefficients-b))
  score <- max(abs(drop(crossprod(X,w/mean(w)*(y-mu)))))/length(y)
  stopifnot(check$converged,point_diff<1e-6,score<1e-7)
  terms <- names(b)
  rows <- lapply(seq_along(b),function(i) {
    L <- rep(0,length(b)); L[i] <- 1
    v <- contrast(b,V,L,df)
    residual_p <- if(rd>0) 2*pt(-abs(v["log_or"]/v["se"]),rd) else NA_real_
    residual_lo <- if(rd>0) exp(v["log_or"]-qt(.975,rd)*v["se"]) else NA_real_
    residual_hi <- if(rd>0) exp(v["log_or"]+qt(.975,rd)*v["se"]) else NA_real_
    data.frame(model=name,domain=domain_name,term=terms[i],
               n=length(y),events=sum(y),df=df,residual_df=rd,
               log_or=unname(v["log_or"]),se=unname(v["se"]),or=unname(v["or"]),
               lower=unname(v["lower"]),upper=unname(v["upper"]),p=unname(v["p"]),
               residual_lower=unname(residual_lo),residual_upper=unname(residual_hi),
               residual_p=unname(residual_p))
  })
  diagnostic <- data.frame(model=name,domain=domain_name,n=length(y),events=sum(y),
    design_df=df,residual_df=rd,rank=fit$rank,covariance_rank=qr(V,tol=1e-9)$rank,
    iterations=fit$iter,converged=fit$converged,
    min_fitted=min(mu),max_fitted=max(mu),max_abs_scaled_score=score,
    glm_point_difference=point_diff,condition_number=kappa(X,exact=TRUE),
    warning_count=length(warnings),warnings=paste(unique(warnings),collapse=" | "),
    flag=if(rd<=0 || fit$rank>=df) "limited_design_information" else
      if(rd<=3) "low_residual_df" else "ok")
  ix <- if(name=="M4") grep("^splines::ns",terms) else grep("^sleep_weekday_category",terms)
  stopifnot(length(ix)==if(name=="M4") 3 else 2)
  subV <- V[ix,ix,drop=FALSE]; bb <- b[ix]
  Fstat <- drop(t(bb)%*%solve(subV,bb))/length(ix)
  joint <- data.frame(model=name,term="sleep",numerator_df=length(ix),denominator_df=df,
    F=Fstat,p=pf(Fstat,length(ix),df,lower.tail=FALSE),
    residual_p=if(rd>0) pf(Fstat,length(ix),rd,lower.tail=FALSE) else NA_real_)
  curve <- NULL; spline_info <- NULL
  if(name=="M4") {
    # Use fitted terms/predvars to reuse the original knots, never refit on the grid.
    grid <- seq(min(d$variables$sleep_weekday_hours),max(d$variables$sleep_weekday_hours),.25)
    stopifnot(8 %in% grid)
    new <- d$variables[rep(1,length(grid)),,drop=FALSE]
    new$sleep_weekday_hours <- grid
    xx <- model.matrix(delete.response(terms(fit)),new,
                      contrasts.arg=fit$contrasts,xlev=fit$xlevels)
    stopifnot(identical(colnames(xx),names(b)))
    ref <- xx[grid==8,,drop=FALSE]
    curve <- do.call(rbind,lapply(seq_along(grid),function(i) {
      L <- xx[i,]-ref[1,]; v <- contrast(b,V,L,df)
      data.frame(hours=grid[i],reference_hours=8,log_or=unname(v["log_or"]),
                 se=unname(v["se"]),or=unname(v["or"]),lower=unname(v["lower"]),
                 upper=unname(v["upper"]),p=unname(v["p"]),
                 observed_n=sum(d$variables$sleep_weekday_hours==grid[i]))
    }))
    basis <- splines::ns(d$variables$sleep_weekday_hours,df=3)
    spline_info <- data.frame(df=3,knot1=attr(basis,"knots")[1],
      knot2=attr(basis,"knots")[2],boundary_low=attr(basis,"Boundary.knots")[1],
      boundary_high=attr(basis,"Boundary.knots")[2],reference=8)
    stopifnot(curve$or[curve$hours==8]==1,curve$se[curve$hours==8]==0)
  }
  list(coefficients=do.call(rbind,rows),diagnostics=diagnostic,joint=joint,
       curve=curve,spline_info=spline_info)
}
run <- function(path,out) {
  raw <- read.csv(path,stringsAsFactors=FALSE,check.names=FALSE,na.strings="")
  flags <- c("design_eligible","primary_complete_case","extended_complete_case",
             "continuous_domain")
  for(n in flags) {
    stopifnot(all(raw[[n]] %in% c(TRUE,FALSE,"True","False")))
    raw[[n]] <- raw[[n]] %in% c(TRUE,"True")
  }
  for(n in names(factor_levels)) raw[[n]] <- factor(raw[[n]],levels=factor_levels[[n]])
  full <- design(raw)
  stopifnot(nrow(raw)==9254,nrow(full$variables)==8704,degf(full)==15,
    sum(full$variables$primary_complete_case)==4315,
    sum(full$variables$extended_complete_case)==4262,
    sum(full$variables$continuous_domain)==4285)
  fits <- lapply(names(specs),function(n) fit_one(full,n,specs[[n]][1],specs[[n]][2]))
  names(fits) <- names(specs)
  dir.create(out,recursive=TRUE,showWarnings=FALSE)
  for(key in c("coefficients","diagnostics","joint"))
    write.csv(do.call(rbind,lapply(fits,function(f) f[[key]])),
              file.path(out,paste0(key,".csv")),row.names=FALSE,na="")
  write.csv(fits$M4$curve,file.path(out,"spline.csv"),row.names=FALSE,na="")
  write.csv(fits$M4$spline_info,file.path(out,"spline_info.csv"),row.names=FALSE,na="")
  writeLines(c(paste("R",getRversion()),paste("survey",packageVersion("survey")),
              capture.output(sessionInfo())),file.path(out,"r_session.txt"))
}
self_test <- function() {
  b <- c(log(2),0); V <- diag(c(.04,.09))
  v <- contrast(b,V,c(1,0),15)
  stopifnot(abs(v["or"]-2)<1e-12,abs(v["se"]-.2)<1e-12,
            v["lower"]<2,v["upper"]>2,v["p"]<.01)
  ref <- contrast(b,V,c(0,0),15)
  stopifnot(ref["or"]==1,ref["lower"]==1,ref["upper"]==1,is.na(ref["p"]))
  cat("R contrast known-answer checks passed\n")
}
if (sys.nframe()==0L) {
  args <- commandArgs(trailingOnly=TRUE)
  if(identical(args,"--self-test")) self_test() else {
    stopifnot(length(args)==2); run(args[1],args[2])
  }
}
