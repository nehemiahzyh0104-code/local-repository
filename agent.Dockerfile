FROM ubuntu:24.04

ARG DEBIAN_FRONTEND=noninteractive
ARG NODE_VERSION=24.22.3

RUN apt-get update \
 && apt-get -y upgrade \
 && apt-get install -y --no-install-recommends \
      bubblewrap ripgrep tmux less jq procps locales \
      ca-certificates curl xz-utils git unzip \
      build-essential python3 python3-matplotlib \
      iverilog verilator yosys gtkwave \
 && sed -i 's/^# *\(zh_SG.UTF-8 UTF-8\)/\1/' /etc/locale.gen \
 && locale-gen \
 && rm -rf /var/lib/apt/lists/* \
 && yosys -V \
 && verilator --version \
 && iverilog -V >/dev/null 2>&1 \
 && python3 -c "import matplotlib; print('matplotlib', matplotlib.__version__)"

RUN apt-get update \
 && apt-get install -y --no-install-recommends libtcl8.6 libreadline8 zlib1g \
 && curl -fsSL -o /tmp/opensta.deb \
      "http://deb.debian.org/debian/pool/main/o/opensta/opensta_0~20191111gitc018cb2+dfsg-1_amd64.deb" \
 && echo "a7e48ea4fb0c3d96c3cf9f65514f6d5e557ebbd6f4a4b9017c6b511b117c7dbc  /tmp/opensta.deb" \
      | sha256sum -c - \
 && dpkg-deb -x /tmp/opensta.deb / \
 && rm -f /tmp/opensta.deb \
 && rm -rf /var/lib/apt/lists/* \
 && sta -version

RUN curl -fsSL "https://nodejs.org/dist/v${NODE_VERSION}/node-v${NODE_VERSION}-linux-x64.tar.xz" \
      -o /tmp/node.tar.xz \
 && tar -xJf /tmp/node.tar.xz -C /usr/local --strip-components=1 --no-same-owner \
 && rm /tmp/node.tar.xz \
 && node -v \
 && npm -v

RUN corepack enable pnpm \
 && npm install -g \
      "@deepseek-ai/dsh@0.2.2-rc.5" \
      "@deepseek-harness-tui/dsh-tui@0.20.2" \
 && npm cache clean --force

RUN curl -fsSL https://antigravity.google/cli/install.sh | bash \
 && mv /root/.local/bin/agy /usr/local/bin/agy \
 && agy --version

ENV HOME=/state \
    DSH_HOME=/state \
    CODEX_HOME=/state/.codex \
    TERM=xterm-256color \
    LANG=zh_SG.UTF-8 \
    LANGUAGE=zh_SG:zh \
    TZ=Asia/Singapore

CMD ["dsh", "web", "--no-open"]
