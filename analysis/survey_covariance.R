# Export aggregate reference matrices only; never export design rows or scores.
source("analysis/survey_regression.R")
args <- commandArgs(trailingOnly=TRUE)
stopifnot(length(args)==2)
raw <- read.csv(args[1],stringsAsFactors=FALSE,check.names=FALSE,na.strings="")
for(n in c("design_eligible","primary_complete_case","extended_complete_case","continuous_domain")) {
  stopifnot(all(raw[[n]] %in% c(TRUE,FALSE,"True","False")))
  raw[[n]] <- raw[[n]] %in% c(TRUE,"True")
}
for(n in names(factor_levels)) raw[[n]] <- factor(raw[[n]],levels=factor_levels[[n]])
full <- design(raw)
stopifnot(nrow(full$variables)==8704,degf(full)==15)
rows <- list()
for(n in names(specs)) {
  d <- full[full$variables[[specs[[n]][1]]],]
  f <- as.formula(paste("hypertension_130_80 ~",specs[[n]][2]))
  fit <- svyglm(f,design=d,family=quasibinomial(),na.action=na.fail,
                control=glm.control(epsilon=1e-10,maxit=100))
  V <- vcov(fit)
  rows[[n]] <- data.frame(model=n,term_row=rep(rownames(V),times=ncol(V)),
    term_col=rep(colnames(V),each=nrow(V)),covariance=as.vector(V))
  if(n=="M4") {
    grid <- seq(3,13.5,.25)
    new <- d$variables[rep(1,length(grid)),,drop=FALSE]
    new$sleep_weekday_hours <- grid
    xx <- model.matrix(delete.response(terms(fit)),new,
                        contrasts.arg=fit$contrasts,xlev=fit$xlevels)
    ix <- grep("^splines::ns",colnames(xx))
    basis <- data.frame(hours=grid,xx[,ix,drop=FALSE],check.names=FALSE)
    write.csv(basis,file.path(args[2],"r_basis.csv"),row.names=FALSE)
  }
}
write.csv(do.call(rbind,rows),file.path(args[2],"r_covariance.csv"),row.names=FALSE)
