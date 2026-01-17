import logging
import config

def get_logger():
    logger = logging.getLogger("KernelAudit")
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        fh = logging.FileHandler(config.LOG_FILE)
        fmt = logging.Formatter('[%(asctime)s] %(message)s', datefmt='%H:%M:%S')
        fh.setFormatter(fmt)
        logger.addHandler(fh)
    return logger
audit_log = get_logger()