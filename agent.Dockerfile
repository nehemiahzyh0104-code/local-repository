FROM ubuntu:24.04

ARG DEBIAN_FRONTEND=noninteractive
ARG NODE_VERSION=24.22.3

RUN apt-get update \
 && apt-get -y upgrade \
 && apt-get install -y --no-install-recommends \
      bubblewrap ripgrep tmux less jq procps locales \
      ca-certificates curl xz-utils git unzip \
      build-essential python3 python3-matplotlib \
      iverilog verilator gtkwave \
      libtcl8.6 libreadline8t64 libffi8 libbz2-1.0 libgomp1 zlib1g \
 && sed -i 's/^# *\(zh_SG.UTF-8 UTF-8\)/\1/' /etc/locale.gen \
 && locale-gen \
 && rm -rf /var/lib/apt/lists/* \
 && iverilog -V >/dev/null 2>&1 \
 && verilator --version \
 && python3 -c "import matplotlib; print('matplotlib', matplotlib.__version__)"

RUN cd /tmp \
 && curl -fsSL -o yosys.deb \
      "http://deb.debian.org/debian/pool/main/y/yosys/yosys_0.66-1_amd64.deb" \
 && echo "71031750ac64270058db50f6b4c193076589c036002812fa4d4ed65bc5f1b730  yosys.deb" \
      | sha256sum -c - \
 && curl -fsSL -o yosys-abc.deb \
      "http://deb.debian.org/debian/pool/main/y/yosys/yosys-abc_0.66-1_amd64.deb" \
 && echo "0decb4570fc23fc6462f53ff097639db5c71845f0d794783832403fe225ec4bc  yosys-abc.deb" \
      | sha256sum -c - \
 && dpkg-deb -x yosys.deb / \
 && dpkg-deb -x yosys-abc.deb / \
 && rm -f yosys.deb yosys-abc.deb \
 && yosys -V

RUN curl -fsSL -o /tmp/opensta.deb \
      "http://deb.debian.org/debian/pool/main/o/opensta/opensta_0~20191111gitc018cb2+dfsg-1_amd64.deb" \
 && echo "a7e48ea4fb0c3d96c3cf9f65514f6d5e557ebbd6f4a4b9017c6b511b117c7dbc  /tmp/opensta.deb" \
      | sha256sum -c - \
 && dpkg-deb -x /tmp/opensta.deb / \
 && rm -f /tmp/opensta.deb \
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
