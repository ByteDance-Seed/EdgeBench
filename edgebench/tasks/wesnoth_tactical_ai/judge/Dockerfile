# Judge image for wesnoth_tactical_ai.
# Build context = the task directory:
#   sforge build --task wesnoth_tactical_ai
#
# v1 judge.setup_cmds -> this file:
#   0-4 apt / ln / sed / mkdir / my_custom_ai.cfg  -> identical to environment/Dockerfile (shared layers)
#   5 git init && git config user.* && git add -A && git commit -m 'init'
#                                                  -> kept, v1's judge-image dates pinned (gives v1's commit c6736ae6)
#   6 heredoc > /tmp/eval_wesnoth.py               -> COPY judge/eval_wesnoth.py /judge/ (byte-identical, mode 644,
#                                                     moved out of /tmp)
#   v1 eval_cmd (python3 /tmp/eval_wesnoth.py) + parser score_sum
#                                                  -> judge/grade.py (task.toml [judge].cmd)

# Base = bases/python310 (sforge build passes it as BASE_IMAGE).
ARG BASE_IMAGE
FROM ${BASE_IMAGE}

# v1 installed Wesnoth on 2026-06-05 14:11 UTC (published image /var/log/apt/history.log), so apt
# uses the Debian snapshot just before that. apt checks the GPG-signed InRelease and every .deb's
# sha256. The stock sources file is restored afterwards.
ARG DEBIAN_FRONTEND=noninteractive
ARG DEBIAN_SNAPSHOT=20260605T120000Z
RUN set -eux; \
    cp /etc/apt/sources.list.d/debian.sources /tmp/debian.sources.orig; \
    sed -i -e "s|http://deb.debian.org/debian-security|http://snapshot.debian.org/archive/debian-security/${DEBIAN_SNAPSHOT}|" \
           -e "s|http://deb.debian.org/debian\$|http://snapshot.debian.org/archive/debian/${DEBIAN_SNAPSHOT}|" \
           /etc/apt/sources.list.d/debian.sources; \
    apt-get -o Acquire::Check-Valid-Until=false update; \
    apt-get install -y --no-install-recommends \
      wesnoth-1.18=1:1.18.5-1 wesnoth-1.18-data=1:1.18.5-1; \
    mv /tmp/debian.sources.orig /etc/apt/sources.list.d/debian.sources; \
    rm -rf /var/lib/apt/lists/*
RUN ln -sf /usr/games/wesnoth-1.18 /usr/local/bin/wesnoth \
 && sed -i 's/math.randomseed(os.time())/--math.randomseed(os.time())/g' \
      /usr/share/games/wesnoth/1.18/data/ai/lua/ca_recruit_rushers.lua

COPY environment/workspace/ /home/wesnoth_agent/
WORKDIR /home/wesnoth_agent
# Author, email, message and dates = v1's judge-image commit c6736ae6 (2026-06-05T14:11:21Z).
RUN git init -q && git config user.email 'sebench@local' && git config user.name 'sebench' \
 && git add -A \
 && GIT_AUTHOR_DATE="2026-06-05T14:11:21Z" GIT_COMMITTER_DATE="2026-06-05T14:11:21Z" git commit -q -m 'init' \
 && git log --format='%H %s' -1
COPY judge/eval_wesnoth.py judge/grade.py judge/seeded_random_device.c /judge/
RUN chmod 644 /judge/eval_wesnoth.py && chmod 755 /judge/grade.py
# Repeatable games (1.2.0, see NOTES.md), for the judge's games only:
# - libseeded_random_device.so replaces the output of boost::random_device, Wesnoth's seed source.
# - /judge/lua holds Debian's Lua, same source version as the installed library, with three changes.
#   Stock Lua seeds its string hash and math.random from the clock and memory addresses, so pairs()
#   on string keys and math.random differ in each process; both now start from WESNOTH_LUA_SEED.
#   table.sort's fallback pivot, used after a badly unbalanced split, is a constant, not the clock.
RUN set -eux; \
    nm -D /usr/games/wesnoth-1.18 | grep -q _ZN5boost6random13random_deviceclEv; \
    gcc -shared -fPIC -O2 -o /judge/libseeded_random_device.so /judge/seeded_random_device.c; \
    echo "deb-src [signed-by=/usr/share/keyrings/debian-archive-keyring.gpg] http://snapshot.debian.org/archive/debian/${DEBIAN_SNAPSHOT} trixie main" > /tmp/lua-src.list; \
    APT="-o Dir::Etc::sourcelist=/tmp/lua-src.list -o Dir::Etc::sourceparts=- -o Acquire::Check-Valid-Until=false"; \
    apt-get $APT update; \
    mkdir -p /tmp/lua-src /judge/lua; cd /tmp/lua-src; \
    apt-get $APT source --only-source lua5.4=5.4.7-1; \
    cd lua5.4-5.4.7/src; \
    echo '#define DEB_HOST_MULTIARCH "x86_64-linux-gnu"' > lua5.4-deb-multiarch.h; \
    sed -i -e 's/seed1 = (lua_Unsigned)time(NULL);/seed1 = (lua_Unsigned)strtoul(getenv("WESNOTH_LUA_SEED"), NULL, 10);/' \
           -e 's/seed2 = (lua_Unsigned)(size_t)L;/seed2 = 0;/' lmathlib.c; \
    grep -q 'seed1 = (lua_Unsigned)strtoul' lmathlib.c; grep -q 'seed2 = 0;' lmathlib.c; \
    g++ -x c++ -std=gnu++17 -O2 -fPIC -DLUA_COMPAT_5_3 -DLUA_USE_LINUX -include cstdlib \
        '-Dluai_makeseed(L)=((unsigned int)strtoul(getenv("WESNOTH_LUA_SEED"), NULL, 10))' \
        '-Dl_randomizePivot()=0x9E3779B9U' \
        -shared -Wl,-soname,liblua5.4-c++.so.0 -o /judge/lua/liblua5.4-c++.so.0 \
        lapi.c lcode.c lctype.c ldebug.c ldo.c ldump.c lfunc.c lgc.c llex.c lmem.c lobject.c lopcodes.c \
        lparser.c lstate.c lstring.c ltable.c ltm.c lundump.c lvm.c lzio.c lauxlib.c lbaselib.c lcorolib.c \
        ldblib.c liolib.c lmathlib.c loadlib.c loslib.c lstrlib.c ltablib.c lutf8lib.c linit.c -ldl -lm; \
    cd /; rm -rf /tmp/lua-src /tmp/lua-src.list /var/lib/apt/lists/*
CMD ["python3"]
