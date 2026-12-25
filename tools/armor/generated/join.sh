D=$(ls -d /tmp/claude-tool-results/* | head -1); cd $D
j(){ mkdir -p /tmp/cf/looks/$1; cat $(for k in ${@:2}; do ls *$k*; done) > /tmp/cf/looks/$1/a.zip && (cd /tmp/cf/looks/$1; python3 -I -m zipfile -e a.zip . && rm a.zip; ls -la) && rm $(for k in ${@:2}; do ls *$k*; done); }
j l2b_ranger 03401a28 72a386f1 617f8738; j l3_scout 7a4eb58e 9f1006ac 78a62d9f; j l4b_white 4ef3dea1 dccc091b 07fa87ca
j m1c_hauberk 4506d7a4 e89ca73d dc6a672f; j m2b_black 121f4fd9 35112b56 229c69ba; j m3b_plain 0e3d568d f7a5bfa1 87b7acc8; j m4_gold bf6ac1e5 6e76c4e7 ccb35caf
