cd /tmp/cf
for l in ${1//,/ }; do bash gL.sh $l "game out" > looks/$l/run.log 2>&1; rm -f g/$l/s/*.npy g/$l/s/*.npz; echo done $l; done
