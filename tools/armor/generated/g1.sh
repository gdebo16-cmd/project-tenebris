P=/home/user/look/v/bin/python; cd /tmp/cf
$P game1.py $1 $2 $3 LeatherChest > $2/c.log 2>&1 &
($P game1.py $1 $2 $3 LeatherShoulders,LeatherForearms,LeatherGloves > $2/a.log 2>&1) &
($P game1.py $1 $2 $3 LeatherLegs,LeatherBoots > $2/b.log 2>&1) &
wait; tail -n 12 $2/*.log
