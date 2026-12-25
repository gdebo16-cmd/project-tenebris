cd /tmp/cf
for l in ${1//,/ }; do bash gL.sh $l "game out" > looks/$l/run.log 2>&1; echo done $l; done
