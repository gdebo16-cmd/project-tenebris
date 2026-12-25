# cp.sh look... : finished pieces and sheet to the shared folder
cd /tmp/cf; O=/mnt/project-files/gear/armor3d
for l in "$@"; do for d in g/$l/p/*/; do n=$(basename $d); mkdir -p $O/game/$n; for f in $d*; do case $f in *.blend1) ;; *) cp "$f" $O/game/$n/;; esac; done; done; cp /tmp/${l}_sheet.jpg /tmp/${l}_poses.jpg $O/_check/; done; du -sh $O/game | cut -f1
