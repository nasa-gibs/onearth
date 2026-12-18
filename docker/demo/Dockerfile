# This Dockerfile must be run from source root

FROM almalinux:10.2

# Upgrade all existing packages
RUN yum -y update && yum clean all

# Install HTTPD and mod_ssl
RUN yum install -y --setopt=install_weak_deps=False httpd mod_ssl perl && \
	yum clean all

RUN mkdir -p /home/oe2
COPY ./docker/demo/start_demo.sh /home/oe2/
COPY ./version.sh /home/oe2/

# Copy Apache configs
COPY ./docker/demo/oe2_demo.conf /etc/httpd/conf.d/

# Set Apache configuration for optimized threading
COPY ./docker/00-mpm.conf /etc/httpd/conf.modules.d/
COPY ./docker/10-worker.conf /etc/httpd/conf.modules.d/
COPY ./docker/cors.conf /etc/httpd/conf.d/

# Copy demo files
COPY ./src/demo /var/www/html/demo

# Add non-root user
RUN groupadd www-data && useradd -g www-data www-data
RUN chmod 755 -R /etc/pki && chmod 1777 /tmp && chown -hR www-data:www-data /etc/httpd/ && chown -hR www-data:www-data /run/httpd/ && chown -hR www-data:www-data /var/www/ && chown -hR www-data:www-data /var/log/httpd/

#setcap to bind to privileged ports as non-root
RUN setcap 'cap_net_bind_service=+ep' /usr/sbin/httpd && getcap /usr/sbin/httpd

# Remove unneeded packages
RUN dnf remove -y kernel-headers kernel-debug-devel python3-devel python3-pip python3-setuptools python3-wheel polkit polkit-libs webkit2gtk3-jsc emacs-filesystem && \
    dnf autoremove -y && \
    dnf clean all && \
    rpm -qa 'openssh*' | xargs -r rpm -e --nodeps

# Generate SSL certs
RUN /usr/libexec/httpd-ssl-gencerts
RUN chown www-data /etc/pki/tls/private/localhost.key

# Change user
USER www-data

# Start HTTPD server
WORKDIR /home/oe2
CMD sh start_demo.sh "$DEBUG_LOGGING"

#interval:30s, timeout:30s, start-period:0s, retries:3
HEALTHCHECK CMD ["curl", "--fail", "-s", "-o", "/dev/null", "http://localhost/demo/"]