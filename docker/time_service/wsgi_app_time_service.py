import sys
import json
import logging
import logging.handlers
import time

from time_service import OnearthTimeService

# Redis host configuration
REDIS_HOST = "{REDIS_HOST}"

# Debug logging configuration, replaced by start_time_service.sh
DEBUG_LOGGING = "{DEBUG_LOGGING}"

# mod_wsgi logs anything written to stderr as [wsgi:error], so log to a dedicated file instead
TIME_SERVICE_LOG = "/var/log/onearth/time_service.log"
try:
    # WatchedFileHandler reopens the file after logrotate moves it
    log_handler = logging.handlers.WatchedFileHandler(TIME_SERVICE_LOG)
except OSError:
    log_handler = logging.StreamHandler(sys.stderr)

# only emit warnings and errors unless debug logging is enabled
logging.basicConfig(handlers=[log_handler], level=logging.WARNING,
                    format="[%(asctime)s] [%(name)s:%(levelname)s] [pid %(process)d:tid %(thread)d] %(message)s")
logging.getLogger("time_service").setLevel(logging.DEBUG if DEBUG_LOGGING == "true" else logging.WARNING)
logger = logging.getLogger("time_service.wsgi")

def detect_cluster_mode(host, port=6379, timeout=10):
    """
    Auto-detect if Redis host is a cluster or single instance.

    This runs once at module import time to determine the correct connection mode.

    Args:
        host: Redis hostname or configuration endpoint
        port: Redis port (default: 6379)
        timeout: Connection timeout in seconds (default: 10)

    Returns:
        bool: True if cluster mode detected, False if single instance
    """

    logger.info("Auto-detecting Redis mode")

    try:
        # Try connecting as a cluster first
        import valkey
        from valkey.cluster import ValkeyCluster

        client = ValkeyCluster(
            host=host,
            port=port,
            decode_responses=True,
            socket_connect_timeout=timeout,
            socket_timeout=timeout
        )

        # Test cluster connection with ping
        client.ping()

        # Check if we actually got cluster info
        cluster_info = client.cluster_info()
        if cluster_info and cluster_info.get('cluster_state') == 'ok':
            # Get node count for logging
            nodes = client.get_nodes()
            primary_count = sum(1 for node in nodes if node.server_type == 'primary')
            replica_count = sum(1 for node in nodes if node.server_type == 'replica')

            logger.info("Auto-detected REDIS CLUSTER: %d primaries, %d replicas", primary_count, replica_count)
            client.close()
            return True
        else:
            logger.info("Cluster connection succeeded but cluster_state not ok, trying single instance")
            client.close()
            raise Exception("Not a valid cluster")

    except Exception as cluster_error:
        # Cluster connection failed, try single instance
        logger.info("Cluster detection failed (%s), trying single instance...", type(cluster_error).__name__)

        try:
            import valkey
            client = valkey.Valkey(
                host=host,
                port=port,
                decode_responses=True,
                socket_connect_timeout=timeout,
                socket_timeout=timeout
            )

            # Test single instance connection
            client.ping()

            # Verify it's not actually a cluster
            try:
                info = client.info('cluster')
                if info.get('cluster_enabled') == 1:
                    logger.warning("Server reports cluster_enabled=1, but cluster connection failed. Using cluster mode anyway.")
                    client.close()
                    return True
            except:
                # INFO CLUSTER command not available or failed - definitely single instance
                pass

            logger.info("Auto-detected SINGLE INSTANCE")
            client.close()
            return False

        except Exception as single_error:
            logger.error("Both cluster and single instance detection failed! Cluster error: %s; "
                         "Single instance error: %s; Defaulting to single instance mode (may cause connection errors)",
                         cluster_error, single_error)
            return False


# Auto-detect cluster mode once at module import time
# This runs ONCE when the WSGI app loads, not per-request
REDIS_CLUSTER_MODE = detect_cluster_mode(REDIS_HOST)
logger.info("Redis connection mode set to: %s", 'CLUSTER' if REDIS_CLUSTER_MODE else 'SINGLE INSTANCE')


# Create a single Redis handler at module level (initialized once when WSGI app loads)
# valkey-py handles all connection pooling internally, so we don't need custom pooling
# This handler is thread-safe and can be called concurrently by multiple threads
time_service = OnearthTimeService()
_redis_handler = time_service.time_service(
    {
        "handler_type": "redis",
        "host": REDIS_HOST,
        "cluster_mode": REDIS_CLUSTER_MODE
    },
    {"filename_format": "basic"}
)


def application(environ, start_response):
    """
    WSGI application for OnEarth Time Service.

    This is the main entry point for all time service requests. The handler
    uses valkey-py's built-in connection pooling, which is thread-safe and
    handles all connection management automatically.
    """
    start_time = time.time()

    try:
        # Get query string
        query_string = environ.get('QUERY_STRING', '')

        # Get headers from WSGI environ
        headers = {}
        for key, value in environ.items():
            if key.startswith('HTTP_'):
                header_name = key[5:].replace('_', '-').title()
                headers[header_name] = value

        # Add UUID if not present (for request tracking)
        if 'UUID' not in headers:
            headers['UUID'] = 'wsgi-request'

        # Call the time service handler (valkey-py handles connection pooling internally)
        response_body, response_headers, status_code = _redis_handler(query_string, headers, {})

        # Convert headers to list of tuples for WSGI
        wsgi_headers = []
        for header_name, header_value in response_headers.items():
            wsgi_headers.append((header_name, header_value))

        # Start the response
        status = f"{status_code} {'OK' if status_code == 200 else 'Error'}"
        start_response(status, wsgi_headers)

        # Log request duration
        duration_ms = (time.time() - start_time) * 1000
        logger.debug("step=wsgi_request duration=%.2fms status=%s uuid=%s", duration_ms, status_code, headers['UUID'])

        # Return response body as bytes
        return [response_body.encode('utf-8')]

    except Exception as e:
        # Handle errors with detailed logging
        duration_ms = (time.time() - start_time) * 1000
        logger.exception("Error in WSGI application after %.2fms: %s", duration_ms, e)

        error_response = json.dumps({
            "err_msg": f"Server error: {str(e)}",
            "error_type": type(e).__name__
        })
        start_response('500 Internal Server Error', [('Content-Type', 'application/json')])
        return [error_response.encode('utf-8')]
