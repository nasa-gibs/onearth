# This Dockerfile must be run from source root
FROM almalinux:10.2

ARG ALMALINUX_VERSION=10
ARG GDAL_VERSION=3.13.2
ENV GDAL_VERSION=$GDAL_VERSION
ARG GIBS_GDAL_RELEASE=1
ENV GIBS_GDAL_RELEASE=$GIBS_GDAL_RELEASE
ARG MRF_VERSION=3.0.3

# Install dependencies
RUN dnf -y update && \
    dnf install -y dnf-plugins-core && \
    dnf groupinstall -y "Development Tools" && \
    dnf install -y 'dnf-command(config-manager)' && \
    dnf install -y 'almalinux-release-devel' && \
    dnf clean all && \
    dnf config-manager --set-enabled crb && \
    dnf config-manager --set-enabled devel && \
	dnf install -y epel-release-10-6.el10 && \
    dnf install -y \
        rpm-build-4.19.1.1 \
        lua-devel-5.4.6 \
        jansson-devel-2.14 \
        libpng-devel-1.6.40 \
        pcre2-devel-10.44 \
        wget-1.24.5 \
        libyaml-devel-0.2.5 \
        libcurl-devel-8.12.1 \
        libjpeg-turbo-devel-3.0.2 \
        libxml2-devel-2.12.5 \
        luarocks-3.9.2 \
        valkey-compat-redis-8.0.11 \
        cronie-1.7.0 \
        logrotate-3.22.0 \
        fribidi-devel-1.0.14 \
        cairo-devel-1.18.2 \
        cmake-3.31.8 \
        harfbuzz-devel-8.4.0 \
        proj-9.6.0 \
        proj-devel-9.6.0 \
        geos-3.13.1 \
        geos-devel-3.13.1 \
        python3-devel-3.12.14 \
        protobuf-c-devel-1.5.0 && \
	dnf clean all

# FastCGI
RUN cd /tmp && \
    ARCH=$(uname -m) && \
    wget https://dl.fedoraproject.org/pub/epel/10/Everything/${ARCH}/Packages/f/fcgi-2.4.7-1.el10_2.${ARCH}.rpm && \
    wget https://dl.fedoraproject.org/pub/epel/10/Everything/${ARCH}/Packages/f/fcgi-devel-2.4.7-1.el10_2.${ARCH}.rpm && \
    dnf install -y ./fcgi-2.4.7-1.el10_2.${ARCH}.rpm ./fcgi-devel-2.4.7-1.el10_2.${ARCH}.rpm && \
	dnf clean all

# libspatialindex
WORKDIR /tmp
RUN wget https://download.osgeo.org/libspatialindex/spatialindex-src-1.8.5.tar.gz
RUN tar xzf spatialindex-src-1.8.5.tar.gz
RUN cd /tmp/spatialindex-src-1.8.5 && \
    ./configure --libdir=/usr/lib64 && \
    make && make install && \
    ldconfig && \
    cd .. && \
    rm -rf /tmp/*


# Install GDAL
RUN pip install --force-reinstall numpy==1.26.4
ENV LD_LIBRARY_PATH=:/usr/local/lib
WORKDIR /tmp
RUN ARCH=$(uname -m) && \
    wget -P /tmp/ https://github.com/nasa-gibs/gibs-gdal/releases/download/v${GDAL_VERSION}-${GIBS_GDAL_RELEASE}/gibs-gdal-${GDAL_VERSION}-${GIBS_GDAL_RELEASE}.el${ALMALINUX_VERSION}.${ARCH}.rpm && \
    rpm -i gibs-gdal-${GDAL_VERSION}-${GIBS_GDAL_RELEASE}.el${ALMALINUX_VERSION}.${ARCH}.rpm && \
    rm -rf /tmp/*

# Fix python gdal install
RUN pip install setuptools wheel
RUN pip install numpy==1.26.4 gdal[numpy]==`gdal-config --version` --no-build-isolation --no-cache-dir --force-reinstall

# Install mrf_apps
RUN git clone --depth 1 --branch v${MRF_VERSION} https://github.com/nasa-gibs/mrf.git && \
    curl "https://raw.githubusercontent.com/OSGeo/gdal/v${GDAL_VERSION}/frmts/mrf/marfa.h" -o /usr/local/include/marfa.h && \
    cd mrf/mrf_apps/ && \
    echo $'PREFIX=/usr/local\nGDAL_ROOT=/usr/local/include/' >> Makefile.lcl && \
    sed -i 's/papszOptions) override/papszOptions)/g' /usr/local/include/marfa.h && \
    make && make install && \
    ldconfig && \
    cp *.py /usr/bin/ && \
    cd /tmp/ && \
    rm -rf /tmp/*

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

# Copy OnEarth to home directory
RUN mkdir -p /home/oe2
WORKDIR /home/oe2
COPY ./ /home/oe2/onearth/

# Remove dependency that conflicts with older version in OnEarth requirements.txt
RUN dnf remove -y python3-dateutil

# Install pip dependencies
RUN pip install -r onearth/docker/deps/requirements.txt
RUN pip install -r onearth/requirements.txt

# Install layer configuration tools
RUN cp /home/oe2/onearth/src/modules/mod_wmts_wrapper/configure_tool/oe2_wmts_configure.py /usr/bin && \
    cp /home/oe2/onearth/src/modules/mod_wmts_wrapper/configure_tool/oe2_reproject_configure.py /usr/bin/

# Build RGBApng2Palpng
WORKDIR /home/oe2/onearth/src/mrfgen
RUN gcc -O3 RGBApng2Palpng.c -o RGBApng2Palpng -lpng

# pip updates
RUN python3 -m pip install --user cython==3.1.2
RUN python3 setup.py build_ext --inplace
RUN python3 -m pip install Shapely==2.1.1

# Install OnEarth utilties, etc.
WORKDIR /home/oe2/onearth/
RUN install -m 755 src/empty_tile/oe_generate_empty_tile.py -D /usr/bin/oe_generate_empty_tile.py && \
    install -m 755 src/generate_legend/oe_generate_legend.py -D /usr/bin/oe_generate_legend.py && \
    install -m 755 src/mrfgen/mrfgen.py -D /usr/bin/mrfgen && \
    install -m 755 src/mrfgen/RgbPngToPalPng.py -D /usr/bin/RgbPngToPalPng.py && \
    install -m 755 src/mrfgen/RgbToPalLib.pyx -D /usr/bin/RgbToPalLib.pyx && \
    install -m 755 src/mrfgen/setup.py -D /usr/bin/setup.py && \
    install -m 755 -t /usr/bin src/mrfgen/RgbToPalLib.cpython-*.so && \
    install -m 755 src/mrfgen/colormap2vrt.py -D /usr/bin/colormap2vrt.py && \
    install -m 755 src/mrfgen/overtiffpacker.py -D /usr/bin/overtiffpacker.py && \
    install -m 755 src/mrfgen/RGBApng2Palpng -D /usr/bin/RGBApng2Palpng && \
    install -m 755 src/mrfgen/oe_validate_palette.py -D /usr/bin/oe_validate_palette.py && \
    install -m 755 src/mrfgen/convert_mrf.py -D /usr/bin/convert_mrf.py && \
    install -m 755 src/scripts/oe_utils.py -D /usr/bin/oe_utils.py && \
    install -m 755 src/scripts/twmsbox2wmts.py -D /usr/bin/twmsbox2wmts.py && \
    install -m 755 src/scripts/wmts2twmsbox.py -D /usr/bin/wmts2twmsbox.py && \
    install -m 755 src/colormaps/bin/colorMaptoHTML_v1.0.py -D /usr/bin/colorMaptoHTML_v1.0.py && \
    install -m 755 src/colormaps/bin/colorMaptoHTML_v1.3.py -D /usr/bin/colorMaptoHTML_v1.3.py && \
    install -m 755 src/colormaps/bin/colorMaptoSLD.py -D /usr/bin/colorMaptoSLD.py && \
    install -m 755 src/colormaps/bin/colorMaptoTXT.py -D /usr/bin/colorMaptoTXT.py && \
    install -m 755 src/colormaps/bin/SLDtoColorMap.py -D /usr/bin/SLDtoColorMap.py && \
    install -m 755 src/vectorgen/oe_vectorgen.py -D /usr/bin/oe_vectorgen && \
    install -m 755 src/vectorgen/oe_create_mvt_mrf.py -D /usr/bin/oe_create_mvt_mrf.py && \
    install -m 755 src/vectorgen/oe_json_to_uvtile.py -D /usr/bin/oe_json_to_uvtile && \
    install -m 755 src/scripts/oe_sync_s3_idx.py -D /usr/bin/oe_sync_s3_idx.py && \
    install -m 755 src/scripts/oe_sync_s3_configs.py -D /usr/bin/oe_sync_s3_configs.py && \
    install -m 755 src/scripts/oe_sync_s3_shapefiles.py -D /usr/bin/oe_sync_s3_shapefiles.py && \
    install -m 755 src/scripts/image_compare.py -D /usr/bin/image_compare.py && \
    install -m 755 docker/wms_service/oe2_wms_configure.py -D /usr/bin/oe2_wms_configure.py && \
    install -m 755 src/modules/time_service/utils/oe_periods_configure.py -D /usr/bin/oe_periods_configure.py && \
    install -m 755 src/modules/time_service/utils/oe_periods_key_converter.py -D /usr/bin/oe_periods_key_converter.py

# Remove unneeded packages
RUN dnf remove -y kernel-headers kernel-debug-devel python3-devel polkit polkit-libs webkit2gtk3-jsc emacs-filesystem && \
    dnf autoremove -y && \
    dnf clean all && \
    rpm -qa 'openssh*' | xargs -r rpm -e --nodeps
RUN pip uninstall -y pip
RUN rm -rf /tmp/*

ARG ONEARTH_VERSION
ENV ONEARTH_VERSION=$ONEARTH_VERSION

# Add non-root user
RUN groupadd www-data && useradd -g www-data www-data
RUN chmod 1777 /tmp && \
    chown -hR www-data:www-data /home/oe2 && \
    chown -hR www-data:www-data /var/log

# Change user
USER www-data

WORKDIR /home/oe2/onearth
