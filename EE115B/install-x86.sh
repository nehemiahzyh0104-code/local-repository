#!/bin/bash
set -euo pipefail

if [[ $(uname -m) != x86_64 ]]; then
    echo "This installer requires 64-bit x86 (x86_64)." >&2
    exit 1
fi
cd "$(dirname "$0")"
workbench=$(pwd -P)

if [[ $(uname -s) == Linux ]]; then
    if ! command -v apt-get >/dev/null; then
        echo "The Linux installer requires a Debian/Ubuntu-compatible apt repository." >&2
        exit 1
    fi

    # Reuse a working toolchain, including tools installed outside apt.
    if command -v make >/dev/null && make tools; then
        exit 0
    fi

    apt=(apt-get)
    if (( EUID != 0 )); then
        apt=(sudo apt-get)
    fi
    "${apt[@]}" update
    "${apt[@]}" install -y build-essential python3 iverilog verilator yosys opensta gtkwave

    # Older releases (including Ubuntu 22.04) package Verilator 4.
    version=$(verilator --version)
    if [[ ! $version =~ ^Verilator[[:space:]]+([0-9]+) ]]; then
        echo "Cannot determine Verilator version: $version" >&2
        exit 1
    fi
    if (( BASH_REMATCH[1] < 5 )); then
        "${apt[@]}" install -y git autoconf flex bison help2man perl libfl-dev zlib1g-dev
        temp_dir=$(mktemp -d)
        trap 'rm -rf "$temp_dir"' EXIT
        git clone --depth 1 --branch v5.032 https://github.com/verilator/verilator.git "$temp_dir/verilator"
        (
            cd "$temp_dir/verilator"
            autoconf
            ./configure --prefix=/usr/local
            make -j2
            if (( EUID == 0 )); then
                make install
            else
                sudo make install
            fi
        )
        export PATH="/usr/local/bin:$PATH"
    fi
    make tools
    exit 0
fi

if [[ $(uname -s) != Darwin ]]; then
    echo "This installer requires Linux or macOS." >&2
    exit 1
fi
if [[ $(sysctl -in sysctl.proc_translated 2>/dev/null || true) == 1 ]]; then
    echo "This installer targets Intel Macs. On Apple Silicon use install-ARM.sh." >&2
    exit 1
fi
temp_dir=$(mktemp -d)
trap 'rm -rf "$temp_dir"' EXIT

default_brew=/usr/local/bin/brew
brew_bin=$(command -v brew || true)
if [[ -z $brew_bin ]]; then
    brew_bin=$default_brew
    if [[ ! -x $brew_bin ]]; then
        curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh -o "$temp_dir/install.sh"
        /bin/bash "$temp_dir/install.sh"
    fi
fi

prefix=$("$brew_bin" --prefix)
export PATH="$prefix/bin:$PATH"
if ! xcrun --find clang++ >/dev/null 2>&1; then
    xcode-select --install || true
    echo "Finish installing Apple's Command Line Tools, then press Return."
    read -r
    xcrun --find clang++ >/dev/null
fi
brew install python icarus-verilog verilator yosys

if ! gtkwave --version >/dev/null 2>&1; then
    formula=randomplum/gtkwave/gtkwave
    brew tap randomplum/gtkwave
    if brew command trust >/dev/null 2>&1; then
        brew trust --formula "$formula"
    fi
    brew install --HEAD "$formula"
fi

if ! python3 -c 'import sys; sys.path.insert(0, "scripts"); from toolchain import find_opensta; sys.exit(find_opensta() is None)'; then
    brew install bazelisk
    git clone --depth 1 https://github.com/parallaxsw/OpenSTA.git "$temp_dir/OpenSTA"
    (
        cd "$temp_dir/OpenSTA"
        bazelisk build -c opt //:sta
        install -d "$workbench/.tools/opensta/usr/bin"
        install -m 755 bazel-bin/sta "$workbench/.tools/opensta/usr/bin/sta"
    )
fi

make tools
