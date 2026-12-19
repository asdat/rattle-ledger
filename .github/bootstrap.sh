#!/usr/bin/env bash
# Drive the pinned upstream bootstrap in separate GitHub-hosted jobs.
set -euo pipefail
grep -qw avx2 /proc/cpuinfo
free -h
df -h .
git init -q upstream
git -C upstream fetch --depth=1 https://github.com/anthropics/rattle.git "$REV"
git -C upstream checkout -q --detach FETCH_HEAD
test "$(git -C upstream rev-parse HEAD)" = "$REV"
export RATTLE_HOME="$PWD/upstream/rattle"
if [[ $1 == proof ]]; then
    install -D -m 755 rattle "$RATTLE_HOME/build/rattle"
    command -v bazel
    ./native.sh
    exit 0
fi
cd "$RATTLE_HOME"
(cd ../antt && rustup target add x86_64-unknown-linux-musl)
source bootstrap/steps.sh
export ANTT_CACHE_DIR="$PWD/build/stage1/antt-cache"
mkdir -p build/stage{1..5}
case "$1" in
    seed)
        build_antt
        generate_sources
        bootstrap/mounts/generate.sh
        compile_with_antt build/stage1/bootstrap
        test -x build/stage1/bootstrap
        tar --zstd -cf ../../reference.tar.zst build/stage1/bootstrap build/compiler
        ;;
    compiler)
        tar --zstd -xf ../../reference.tar.zst
        # Populate the Cargo cache needed by the offline image build.
        build_antt
        bootstrap/mounts/generate.sh
        # Run the complete pinned stage 2–5 tail, including its byte comparison.
        sed -n '/^echo "Stage 2"$/,$p' bootstrap.sh > build/final-stages.sh
        grep -q '^diff --recursive --brief build/stage4 build/stage5' build/final-stages.sh
        source build/final-stages.sh
        test -x build/rattle
        ;;
    *) exit 2 ;;
esac
