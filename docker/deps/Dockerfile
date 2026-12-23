# This Dockerfile must be run from source root

# This version of the Dockerfile packs commands together to minimize layers and
# to minimize image size.

FROM almalinux:10.3

# Set by BuildKit to the target platform's architecture (amd64, arm64)
ARG TARGETARCH

# Install dependencies
RUN dnf -y update && \
    dnf groupinstall -y "Development Tools" && \
    dnf install -y 'dnf-command(config-manager)' && \
    dnf install -y 'almalinux-release-devel' && \
    dnf clean all && \
    dnf config-manager --set-enabled crb && \
    dnf config-manager --set-enabled devel && \
	dnf install -y epel-release-10-6.el10 && \
    dnf install -y \
        lua-devel-5.4.8 \
        jansson-devel-2.14 \
        libpng-devel-1.6.40 \
        pcre2-devel-10.44 \
        wget-1.24.5 \
        libyaml-devel-0.2.5 \
        libcurl-devel-8.12.1-9.el10_3 \
        libjpeg-turbo-devel-3.0.2 \
        libxml2-devel-2.12.5 \
        mod_ssl-1:2.4.63-20.el10_3.1 \
        openssl-devel-1:3.5.10 \
        luarocks-3.9.2 \
        valkey-compat-redis-8.1.13 \
        cronie-1.7.0 \
        logrotate-3.22.0 \
        python3-devel-3.12.16 \
        cmake-3.31.8 \
        parallel && \
    dnf clean all

# Silence the parallel citation
RUN echo 'will cite' | parallel --citation || true

# Install supercronic
WORKDIR /tmp
RUN GOARCH=${TARGETARCH:-$(uname -m | sed -e 's/x86_64/amd64/' -e 's/aarch64/arm64/')} && \
    wget https://go.dev/dl/go1.27.5.linux-${GOARCH}.tar.gz && \
    tar xf go1.27.5.linux-${GOARCH}.tar.gz && \
    mv go /usr/local/ && \
    ln -s /usr/local/go/bin/go /usr/local/bin/go && \
    wget https://github.com/aptible/supercronic/archive/refs/tags/v0.2.52.tar.gz && \
    tar xf v0.2.52.tar.gz && \
    cd supercronic-0.2.52 && \
    sed -i 's/386 arm arm64//g' build.sh && \
    go mod tidy && \
    go mod vendor && \
    GOOS=linux GOARCH=${GOARCH} CGO_ENABLED=0 go build -ldflags="-X 'main.Version=v0.2.46'" -o /usr/local/bin/supercronic-linux-${GOARCH} && \
    ln -s /usr/local/bin/supercronic-linux-${GOARCH} /usr/local/bin/supercronic

# Install yq
WORKDIR /tmp
RUN GOBIN=/usr/local/bin/ go install github.com/mikefarah/yq/v4@master

# Clean prometheus client_golang
WORKDIR /root/go/pkg/mod/github.com/prometheus/
RUN cd client_golang@v1.25.0 && \
    go mod tidy && \
    go clean -modcache && \
    cd /tmp/ && \
    rm -rf /tmp/* && \
    rm -rf /usr/local/go /usr/local/bin/go

# Install brunsli dependency
WORKDIR /tmp
RUN git clone --depth=1 https://github.com/google/brunsli.git && \
    cd brunsli && \
    git fetch --depth=1 origin 66de4d6386f2cd1b44d8509ac12b586299a6cdb8 && \
    git checkout 66de4d6386f2cd1b44d8509ac12b586299a6cdb8 && \
    git submodule update --init --recursive && \
    cmake -DCMAKE_PREFIX_PATH=/usr/local/ -DCMAKE_INSTALL_PREFIX=/usr/local/ -DCMAKE_INSTALL_LIBDIR=lib -DCMAKE_BUILD_TYPE=Release -B out && \
    cmake --build out --config Release && \
    cd out && make && make install && \
    cp /tmp/brunsli/out/artifacts/cbrunsli /usr/local/bin/ && \
    cp /tmp/brunsli/out/artifacts/dbrunsli /usr/local/bin/ && \
    export LD_LIBRARY_PATH=:/usr/local/lib && \
    ldconfig && \
    cd /tmp/ && rm -rf /tmp/brunsli

# Download RPM source for Apache
WORKDIR /tmp
RUN dnf install -y yum-utils-4.7.0 rpm-build-4.19.1.1 && \
    dnf clean all && \
    yumdownloader --source httpd-2.4.63-20.el10_3.1 && \
    HOME="/tmp" rpm -ivh httpd-*.src.rpm && \
    # SECURITY FIX (REVERT LATER): Override Release field in httpd.spec to force build dependencies
    # to use patched version 20.el10_3.1 instead of vulnerable 20.el10.1
    # Addresses vulnerable packages: httpd, httpd-core, httpd-devel, httpd-filesystem,
    # httpd-manual, httpd-tools, mod_lua, mod_ssl (all 20.el10.1 -> 20.el10_3.1)
    sed -i 's/Release: 20%{?dist}\.1/Release: 20.el10_3.1/g' /tmp/rpmbuild/SPECS/httpd.spec && \
    yum-builddep -y /tmp/rpmbuild/SPECS/httpd.spec

# Copy OnEarth to home directory
RUN mkdir -p /home/oe2
WORKDIR /home/oe2
COPY ./ /home/oe2/onearth/

# Install pip dependencies
RUN pip install -r onearth/docker/deps/requirements.txt

WORKDIR /tmp

# Install APR patch
RUN wget http://archive.apache.org/dist/apr/apr-1.7.5.tar.gz && \
    tar xf apr-1.7.5.tar.gz && \
    cd /tmp/apr-1.7.5 && \
    patch  -p2 < /home/oe2/onearth/src/modules/mod_mrf/apr_FOPEN_RANDOM.patch && \
    ./configure --prefix=/usr/local/apr && \
    make && make install

WORKDIR /tmp
RUN wget http://archive.apache.org/dist/apr/apr-util-1.6.3.tar.gz && \
    tar xf apr-util-1.6.3.tar.gz && \
    cd /tmp/apr-util-1.6.3 && \
    ./configure --prefix=/usr/local/apr --with-apr=/usr/local/apr --with-ldap && \
    make && make install

# Configure the mod_proxy patch, rebuild the RPM and install it
WORKDIR /tmp/rpmbuild/SPECS
RUN sed -i 's:--with-apr=%{_prefix}:--with-apr=/usr/local/apr/bin/apr-1-config:g' httpd.spec && \
    sed -i 's:--with-apr-util=%{_prefix}:--with-apr-util=/usr/local/apr/bin/apu-1-config:g' httpd.spec && \
    sed -i '/xmlto man/d' httpd.spec && \
    HOME="/tmp" rpmbuild -bp httpd.spec && \
    ls /home/oe2/onearth && \
    cp /home/oe2/onearth/docker/mod_proxy_http.patch /tmp/rpmbuild/SOURCES && \
    cp /home/oe2/onearth/docker/proxypass_nomain_flag.patch /tmp/rpmbuild/SOURCES && \
    patch -p2 < /home/oe2/onearth/docker/http_rpm_spec.patch && \
    HOME="/tmp" QA_RPATHS=$(( 0x0002 )) rpmbuild -ba httpd.spec && \
    yum -y remove httpd httpd-devel httpd-tools && \
    yum -y install system-logos-httpd /etc/mime.types sscg && \
    yum clean all && \
    rpm -ivh /tmp/rpmbuild/RPMS/*/httpd*.rpm && \
    rpm -ivh /tmp/rpmbuild/RPMS/*/mod_ssl*.rpm && \
    rpm -ivh /tmp/rpmbuild/RPMS/*/mod_lua*.rpm && \
    sed -i 's/\\"%{User-Agent}i\\"" combined/\\"%{User-Agent}i\\" \\"%{X-Forwarded-For}i\\"" combined/' /etc/httpd/conf/httpd.conf && \
    sed -i 's/\\"%{User-Agent}i\\" %I %O" combinedio/\\"%{User-Agent}i\\" \\"%{X-Forwarded-For}i\\" %I %O" combinedio/' /etc/httpd/conf/httpd.conf && \
    grep -q 'X-Forwarded-For' /etc/httpd/conf/httpd.conf || { echo "ERROR: LogFormat modification failed"; exit 1; } && \
    cd / && rm -rf /tmp/apr-1.7.4* /tmp/apr-util-1.6.3* /tmp/httpd-2.4.63* /tmp/rpmbuild*

# Install mod_receive
WORKDIR /home/oe2/onearth/src/modules/mod_receive/src/
RUN cp /home/oe2/onearth/ci/Makefile.lcl .
RUN make && make install

# Generate SSL certs for bootstrap to complete
RUN /usr/libexec/httpd-ssl-gencerts

# Install AHTSE dependencies
WORKDIR /home/oe2/onearth/src/modules/AHTSE/
RUN bash bootstrap.bash

RUN dnf remove -y cmake && \
    dnf clean all && \
    rpm -qa 'openssh*' | xargs -r rpm -e --nodeps

WORKDIR /home/oe2
RUN rm -rf ./onearth /tmp/*
