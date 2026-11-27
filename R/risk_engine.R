# Financial Risk Analytics | base R implementation of the daily engine.
# Run from the repository root; report.Rmd executes this entire script.
# The Python implementation is independently executed. R uses its own RNG stream.
set.seed(20261127)
N <- 200000L; V <- 1000000; nu <- 5; alphas <- c(.975,.99)
assets <- c('NoDur','Durbl','Manuf','Enrgy','Chems','BusEq','Telcm','Utils','Shops','Hlth','Money','Other')
w <- rep(1/12,12); stopifnot(abs(sum(w)-1)<1e-12)
THRESHOLD <- 30000; TRAIN <- 1000L
out <- 'results_r'; fig <- 'figures_r'
dir.create(out,showWarnings=FALSE); dir.create(fig,showWarnings=FALSE)
write_result <- function(x,name) {write.csv(x,file.path(out,paste0(name,'.csv')),row.names=FALSE); x}
# Parse only the value-weighted daily section; returns are percentages.
source_zip <- 'data/12_Industry_Portfolios_daily_CSV.zip'
entry <- unzip(source_zip,list=TRUE)$Name[1]
con <- unz(source_zip,entry,open='rt'); lines <- readLines(con,warn=FALSE); close(con)
a <- which(trimws(lines)=='Average Value Weighted Returns -- Daily')
b <- which(trimws(lines)=='Average Equal Weighted Returns -- Daily')
rows <- lines[(a+2):(b-1)]; rows <- rows[grepl('^[0-9]{8},',rows)]
raw <- read.csv(text=paste(c(paste(c('Date',assets),collapse=','),rows),collapse='\n'),check.names=FALSE)
raw$Date <- as.Date(as.character(raw$Date),format='%Y%m%d')
full <- as.matrix(raw[,assets]); full[full %in% c(-99.99,-999)] <- NA_real_; full <- full/100
stopifnot(!anyNA(raw$Date),!anyDuplicated(raw$Date),!is.unsorted(raw$Date),!anyNA(full),all(full>=-1))
keep <- raw$Date>=as.Date('1990-01-01'); X <- full[keep,,drop=FALSE]; dates <- raw$Date[keep]; pr <- drop(X %*% w); loss <- -V*pr
write_result(data.frame(date=raw$Date,full,Portfolio=drop(full%*%w),check.names=FALSE),'full_history_returns')
write_result(data.frame(date=dates,X,Portfolio=pr,check.names=FALSE),'daily_returns')
win <- function(a,b) X[format(dates,'%Y-%m')>=a & format(dates,'%Y-%m')<=b,,drop=FALSE]
windows <- list(Baseline=c('2017-01','2019-12'),GFC=c('2007-01','2009-12'),COVID=c('2020-01','2020-12'),'2022 shock'=c('2022-01','2022-12'))
base <- win('2017-01','2019-12'); m0 <- colMeans(base); C0 <- cov(base)
# Covariance-matched Student t: covariance is C, NOT C*nu/(nu-2).
exact_risk <- function(mu,sig,a,model,df=nu) {
  if(model=='Gaussian') {z<-qnorm(a); return(c(VaR=mu+sig*z,ES=mu+sig*dnorm(z)/(1-a)))}
  z<-qt(a,df); s<-sig*sqrt((df-2)/df)
  c(VaR=mu+s*z,ES=mu+s*(df+z^2)/(df-1)*dt(z,df)/(1-a))
}
# Rockafellar-Uryasev tail functional; influence-function MCSE for continuous losses.
measure <- function(x,a,discrete=FALSE) {
  q<-as.numeric(quantile(x,a,type=if(discrete) 1 else 7)); u<-pmax(x-q,0)/(1-a)
  c(VaR=q,ES=q+mean(u),MCSE=sd(u)/sqrt(length(x)))
}
draw <- function(m,C,model,n=N,df=nu) {
  Z<-matrix(rnorm(n*length(w)),n,length(w)) %*% chol(C)
  if(model=='Student t') Z<-Z*sqrt((df-2)/rchisq(n,df))
  -V*drop(sweep(Z,2,m,'+') %*% w)
}
# Descriptive asset statistics: moment-based skewness and excess kurtosis.
asset_stats <- do.call(rbind,lapply(seq_len(ncol(X)+1),function(i){x<-if(i<=ncol(X)) X[,i] else pr; z<-(x-mean(x))/sqrt(mean((x-mean(x))^2)); data.frame(asset=c(assets,'Portfolio')[i],weight=c(w,1)[i],mean_pct=100*mean(x),sd_pct=100*sd(x),skew=mean(z^3),excess_kurtosis=mean(z^4)-3)}))
write_result(asset_stats,'asset_statistics'); write.csv(cor(X),file.path(out,'correlation.csv'))
scenarios<-list(); sr<-list(); histrows<-list(); rr<-list(); samples<-list()
for(name in names(windows)) {
  x<-do.call(win,as.list(windows[[name]])); h<-if(name=='Baseline') 0 else .5
  m<-(1-h)*colMeans(x)+h*m0; C<-(1-h)*cov(x)+h*C0; scenarios[[name]]<-list(m=m,C=C)
  p<-drop(x %*% w); cc<-cor(x)
  sr[[name]]<-data.frame(scenario=name,days=nrow(x),shrink=h,raw_mean_pct=100*mean(p),raw_sd_pct=100*sd(p),raw_avg_corr=mean(cc[upper.tri(cc)]),model_mean_pct=100*sum(m*w),model_sd_pct=100*sqrt(drop(t(w)%*%C%*%w)))
  for(a in alphas) {e<-measure(-V*p,a,TRUE); histrows[[length(histrows)+1]]<-data.frame(scenario=name,alpha=a,n=length(p),VaR=e[1],ES=e[2],expected_tail_count=length(p)*(1-a))}
}
C<-2.5^2*(.6*C0+.4*outer(sqrt(diag(C0)),sqrt(diag(C0)))); m<-m0-.005
scenarios[['Severe hypothetical']]<-list(m=m,C=C)
sr[['Severe hypothetical']]<-data.frame(scenario='Severe hypothetical',days=0,shrink=NA,raw_mean_pct=NA,raw_sd_pct=NA,raw_avg_corr=NA,model_mean_pct=100*sum(m*w),model_sd_pct=100*sqrt(drop(t(w)%*%C%*%w)))
scenario_parameters<-write_result(do.call(rbind,sr),'scenario_parameters'); historical_reference<-write_result(do.call(rbind,histrows),'historical_reference')
for(name in names(scenarios)) {
  m<-scenarios[[name]]$m; C<-scenarios[[name]]$C; stopifnot(min(eigen(C,symmetric=TRUE,only.values=TRUE)$values)>0)
  mu<- -V*sum(m*w); sig<-V*sqrt(drop(t(w)%*%C%*%w))
  for(model in c('Gaussian','Student t')) {
    x<-draw(m,C,model); samples[[paste(name,model)]]<-x
    for(a in alphas) {
      e<-measure(x,a); truth<-exact_risk(mu,sig,a,model)
      rr[[length(rr)+1]]<-data.frame(scenario=name,model=model,alpha=a,n=N,VaR=e[1],ES=e[2],MCSE_ES=e[3],CI_low=e[2]-1.96*e[3],CI_high=e[2]+1.96*e[3],exact_VaR=truth[1],exact_ES=truth[2],z_error=(e[2]-truth[2])/e[3],prob_loss_gt_3pct=mean(x>THRESHOLD))
    }
  }
}
risk_estimates<-write_result(do.call(rbind,rr),'risk_estimates'); stopifnot(all(risk_estimates$ES>=risk_estimates$VaR))
# Paired row bootstrap preserves cross-sectional dependence but cannot invent extremes.
hx<- -V*drop(base %*% w); boot<-sample(hx,N,replace=TRUE)
historical_bootstrap<-write_result(do.call(rbind,lapply(alphas,function(a){e<-measure(boot,a,TRUE);data.frame(alpha=a,VaR=e[1],ES=e[2],MCSE_conditional=e[3],source_days=length(hx))})),'historical_bootstrap')
# Prefix convergence and independent numerical uncertainty checks.
m<-scenarios$GFC$m; C<-scenarios$GFC$C; truth<-exact_risk(-V*sum(m*w),V*sqrt(drop(t(w)%*%C%*%w)),.99,'Student t')[2]
convergence<-write_result(do.call(rbind,lapply(c(1000,5000,10000,50000,200000),function(n){e<-measure(samples[['GFC Student t']][seq_len(n)],.99);data.frame(n=n,ES=e[2],MCSE=e[3],CI_low=e[2]-1.96*e[3],CI_high=e[2]+1.96*e[3],exact_ES=truth)})),'convergence')
mc_repetitions<-write_result(do.call(rbind,lapply(1:40,function(j){e<-measure(draw(m,C,'Student t',50000),.99);data.frame(rep=j,n=50000,ES=e[2],MCSE=e[3],exact_ES=truth,covered=abs(e[2]-truth)<=1.96*e[3])})),'mc_repetitions')
# Calibration uncertainty: circular blocks of 10 aligned daily rows.
block_rows <- function(x,k=10L) {n<-nrow(x); starts<-sample.int(n,ceiling(n/k),replace=TRUE)-1L; idx<-as.vector(t(outer(starts,0:(k-1),"+")))%%n+1L; x[idx[seq_len(n)],,drop=FALSE]}
parrows<-list()
for(name in c('Baseline','GFC','COVID')) {
  x<-do.call(win,as.list(windows[[name]]))
  for(j in 1:500) {
    b<-block_rows(base); s<-block_rows(x)
    m<-if(name=='Baseline') colMeans(b) else .5*(colMeans(b)+colMeans(s)); C<-if(name=='Baseline') cov(b) else .5*(cov(b)+cov(s))
    e<-exact_risk(-V*sum(m*w),V*sqrt(drop(t(w)%*%C%*%w)),.99,'Student t')[2]
    parrows[[length(parrows)+1]]<-data.frame(scenario=name,rep=j,ES=e)
  }
}
parameter_bootstrap<-write_result(do.call(rbind,parrows),'parameter_bootstrap')
parameter_uncertainty<-write_result(do.call(rbind,lapply(c('Baseline','GFC','COVID'),function(s){q<-quantile(parameter_bootstrap$ES[parameter_bootstrap$scenario==s],c(.025,.5,.975));data.frame(scenario=s,p025=q[1],median=q[2],p975=q[3])})),'parameter_uncertainty')
# Rare-event experiment. Under Q=N(k,1) likelihood ratio is exp(-k*z+k^2/2).
mu<- -V*sum(m0*w); sig<-V*sqrt(drop(t(w)%*%C0%*%w)); k<-(THRESHOLD-mu)/sig; rare_truth<-pnorm(k,lower.tail=FALSE)
isrows<-list()
for(n in c(1000,10000,100000,200000)) for(method in c('Crude MC','Importance sampling')) {
  val<-se<-numeric(30)
  for(j in 1:30) {z<-rnorm(n,mean=if(method=='Importance sampling') k else 0); y<-(z>k)*(if(method=='Importance sampling') exp(-k*z+k^2/2) else 1); val[j]<-mean(y);se[j]<-sd(y)/sqrt(n)}
  isrows[[length(isrows)+1]]<-data.frame(n=n,method=method,reps=30,estimate=mean(val),empirical_sd=sd(val),mean_MCSE=mean(se),RMSE=sqrt(mean((val-rare_truth)^2)),exact_probability=rare_truth,zero_runs=sum(val==0))
}
importance_sampling<-write_result(do.call(rbind,isrows),'importance_sampling')
# Rolling forecasts: only previous 1000 observations, one day ahead.
fore<-list()
for(i in (TRAIN+1):length(pr)) {
  x<-loss[(i-TRAIN):(i-1)]; mu<-mean(x); sig<-sd(x); ew<-x[1]^2
  ew <- .94^(length(x)-1)*x[1]^2 + .06*sum(.94^((length(x)-2):0)*x[-1]^2)
  for(a in alphas) for(model in c('Gaussian','Student t','Historical','EWMA normal','EWMA t')) {
    e<-if(model=='Historical') measure(x,a,TRUE) else if(model %in% c('EWMA normal','EWMA t')) exact_risk(0,sqrt(ew),a,if(model=='EWMA t') 'Student t' else 'Gaussian') else exact_risk(mu,sig,a,model)
    q<-e[1]; y<-loss[i]; fore[[length(fore)+1]]<-data.frame(date=dates[i],model=model,alpha=a,loss=y,VaR=q,ES=e[2],hit=as.integer(y>q),pinball=(a-as.integer(y<q))*(y-q))
  }
}
backtest_forecasts<-write_result(do.call(rbind,fore),'backtest_forecasts')
ll<-function(n0,n1,p){(if(n1==0) 0 else n1*log(p))+(if(n0==0) 0 else n0*log1p(-p))}
btr<-list()
for(a in alphas) for(model in unique(backtest_forecasts$model)) {
  g<-backtest_forecasts[backtest_forecasts$alpha==a & backtest_forecasts$model==model,]
  h<-g$hit;n<-length(h);j<-sum(h); uc<-max(0,2*(ll(n-j,j,j/n)-ll(n-j,j,1-a)))
  h0<-h[-n];h1<-h[-1]; n00<-sum(h0==0 & h1==0);n01<-sum(h0==0 & h1==1);n10<-sum(h0==1 & h1==0);n11<-sum(h0==1 & h1==1)
  ind<-if(n00+n01==0 || n10+n11==0) NA_real_ else max(0,2*(ll(n00,n01,n01/(n00+n01))+ll(n10,n11,n11/(n10+n11))-ll(n00+n10,n01+n11,(n01+n11)/(n-1))))
  btr[[length(btr)+1]]<-data.frame(model=model,alpha=a,n=n,exceptions=j,expected=n*(1-a),hit_rate=j/n,kupiec_p=pchisq(uc,1,lower.tail=FALSE),exact_binomial_p=binom.test(j,n,1-a)$p.value,independence_p=pchisq(ind,1,lower.tail=FALSE),conditional_p=pchisq(uc+ind,2,lower.tail=FALSE),mean_pinball=mean(g$pinball),n00=n00,n01=n01,n10=n10,n11=n11)
}
backtest_summary<-write_result(do.call(rbind,btr),'backtest_summary')
# Sensitivity: covariance-matched t, stress volatility and pairwise correlations.
sensitivity<-expand.grid(df=c(4,5,8,15),vol_multiplier=c(1,1.5,2,2.5),corr_mix=c(0,.25,.5))
sensitivity$VaR<-sensitivity$ES<-NA_real_
for(i in seq_len(nrow(sensitivity))) {g<-sensitivity[i,]; C<-g$vol_multiplier^2*((1-g$corr_mix)*C0+g$corr_mix*outer(sqrt(diag(C0)),sqrt(diag(C0))));e<-exact_risk(-V*sum(m0*w),V*sqrt(drop(t(w)%*%C%*%w)),.99,'Student t',g$df);sensitivity[i,c('VaR','ES')]<-as.list(e)}
write_result(sensitivity,'sensitivity')
# Euler decomposition of ES under an elliptical distribution, fixed portfolio weights.
attr<-list()
for(name in names(scenarios)) {m<-scenarios[[name]]$m;C<-scenarios[[name]]$C;s<-sqrt(drop(t(w)%*%C%*%w));e<-exact_risk(-V*sum(m*w),V*s,.99,'Student t')[2];f<-(e+V*sum(m*w))/(V*s);contrib<-V*w*(-m+f*drop(C%*%w)/s);stopifnot(isTRUE(all.equal(sum(contrib),as.numeric(e))));attr[[name]]<-data.frame(scenario=name,asset=assets,weight=w,ES_contribution=contrib,share=contrib/e)}
risk_attribution<-write_result(do.call(rbind,attr),'risk_attribution')
# Hypothetical 24-month recovery, initial 25% shock. Common random numbers.
nr<-50000; H<-24; sig<-sd(tapply(log1p(drop(base%*%w)),format(dates[format(dates,"%Y") %in% c("2017","2018","2019")],"%Y-%m"),sum)); noise<-matrix(rnorm(nr*H,sd=sig),nr,H)
drifts<-list('V-shaped'=c(rep(.055,6),rep(.008,18)),'W-shaped'=c(rep(.055,4),-.16,rep(.035,7),rep(.008,12)),'Slow recovery'=c(rep(.005,6),rep(.025,12),rep(.008,6)))
rec<-list(); path<-list()
for(name in names(drifts)) {
  increments<-sweep(noise,2,drifts[[name]],'+'); cumul<-increments
  for(j in 2:H) cumul[,j]<-cumul[,j-1]+increments[,j]
  wealth<-cbind(.75,.75*exp(cumul)); hit<-wealth>=1; reached<-rowSums(hit)>0; fp<-max.col(hit,ties.method='first')-1; p<-mean(reached)
  peak<-rep(1,nr); maxdd<-rep(0,nr)
  for(j in 1:ncol(wealth)) {peak<-pmax(peak,wealth[,j]);maxdd<-pmax(maxdd,1-wealth[,j]/peak)}
  rec[[name]]<-data.frame(scenario=name,n=nr,prob_recover_12=mean(rowSums(hit[,1:13])>0),prob_recover_24=p,MCSE_prob=sqrt(p*(1-p)/nr),prob_terminal_above_initial=mean(wealth[,25]>=1),median_first_passage_recovered_only=median(fp[reached]),mean_max_drawdown=mean(maxdd),median_terminal=median(wealth[,25]))
  q<-apply(wealth,2,quantile,c(.05,.5,.95));path[[name]]<-data.frame(scenario=name,month=0:H,p05=q[1,],median=q[2,],p95=q[3,])
}
recovery_summary<-write_result(do.call(rbind,rec),'recovery_summary'); recovery_paths<-write_result(do.call(rbind,path),'recovery_paths'); stopifnot(all(recovery_summary$prob_recover_24>=recovery_summary$prob_recover_12),nrow(backtest_forecasts)==(length(pr)-TRAIN)*10)
# Figures. R outputs are intentionally separated from the executed Python preview.
cols<-c('#245B78','#D17939','#19877E','#9C4E66','#68788D')
plot_png<-function(name,expr){png(file.path(fig,paste0(name,'.png')),width=1500,height=760,res=170);par(mar=c(4.5,4.8,3.2,1));force(expr);dev.off()}
plot_png('returns',{plot(dates,100*pr,type='l',col=cols[1],xlab='Date',ylab='Daily return (%)',main='Observed portfolio returns');abline(h=0,col='grey')})
plot_png('stress',{r<-risk_estimates[risk_estimates$alpha==.99,]; mat<-matrix(r$ES/1000,nrow=2);bp<-barplot(mat,beside=TRUE,names.arg=names(scenarios),col=cols[1:2],cex.names=.7,ylab='99% ES (USD thousands)',main='Tail risk by scenario');legend('topleft',c('Gaussian','Student t'),fill=cols[1:2],bty='n')})
plot_png('convergence',{g<-convergence;plot(g$n,g$ES/1000,log='x',type='b',pch=19,col=cols[1],ylim=range(c(g$CI_low,g$CI_high))/1000,xlab='Simulation draws (log scale)',ylab='99% ES (USD thousands)',main='GFC Student t convergence');arrows(g$n,g$CI_low/1000,g$n,g$CI_high/1000,angle=90,code=3,length=.04,col=cols[1]);abline(h=g$exact_ES[1]/1000,lty=2,col=cols[2])})
plot_png('importance_sampling',{g<-importance_sampling;plot(range(g$n),range(g$RMSE),log='xy',type='n',xlab='Draws per replication',ylab='RMSE',main='Crude versus importance sampling');for(i in 1:2){z<-g[g$method==unique(g$method)[i],];lines(z$n,z$RMSE,type='b',pch=19,col=cols[i])};legend('topright',unique(g$method),col=cols[1:2],lty=1,pch=19,bty='n')})
plot_png('backtest',{g<-backtest_forecasts[backtest_forecasts$model=='Student t' & backtest_forecasts$alpha==.99,];plot(g$date,g$loss/1000,type='l',col=cols[1],xlab='Date',ylab='USD thousands',main='One-day-ahead Student t VaR',ylim=range(c(g$loss,g$VaR))/1000);lines(g$date,g$VaR/1000,col=cols[2]);points(g$date[g$hit==1],g$loss[g$hit==1]/1000,pch=19,col='red');legend('topleft',c('Realized loss','99% VaR','Breach'),col=c(cols[1:2],'red'),lty=c(1,1,NA),pch=c(NA,NA,19),bty='n')})
plot_png('recovery',{g<-recovery_paths;plot(0:24,rep(1,25),type='n',ylim=range(c(g$p05,g$p95)),xlab='Months after shock',ylab='Relative wealth',main='Hypothetical recovery scenarios');for(i in 1:3){z<-g[g$scenario==names(drifts)[i],];polygon(c(z$month,rev(z$month)),c(z$p05,rev(z$p95)),border=NA,col=adjustcolor(cols[i],alpha.f=.1));lines(z$month,z$median,col=cols[i],lwd=2)};abline(h=1,lty=2);legend('topleft',names(drifts),col=cols[1:3],lty=1,bty='n')})
plot_png('loss_distribution',{x<-samples[['GFC Gaussian']]/1000;y<-samples[['GFC Student t']]/1000;d1<-density(x);d2<-density(y);plot(d1,xlim=c(-100,100),ylim=c(0,max(d1$y,d2$y)),col=cols[1],main='GFC loss density',xlab='USD thousands');lines(d2,col=cols[2]);abline(v=quantile(x,.99),col=cols[1],lty=2);abline(v=quantile(y,.99),col=cols[2],lty=2);legend('topright',c('Gaussian','Student t'),col=cols[1:2],lty=1,bty='n')})
plot_png('sensitivity',{g<-sensitivity[sensitivity$df==5,];mat<-xtabs(ES~vol_multiplier+corr_mix,g)/1000;image(1:4,1:3,mat,axes=FALSE,xlab='Volatility multiplier',ylab='Correlation blend',main='99% ES sensitivity (USD thousands)',col=hcl.colors(20,'YlOrRd',rev=TRUE));axis(1,1:4,rownames(mat));axis(2,1:3,colnames(mat));for(i in 1:4) for(j in 1:3) text(i,j,round(mat[i,j]))})
writeLines(capture.output(sessionInfo()),file.path(out,'sessionInfo.txt'))
message('R analysis complete. Results: ',out,'; figures: ',fig)
