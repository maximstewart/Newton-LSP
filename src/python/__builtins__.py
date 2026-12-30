# Python imports
import builtins
import logging
import os

# Lib imports

# Application imports



BASE_PATH = os.path.dirname(os.path.abspath(__file__))
TEMP_PATH = os.path.join(BASE_PATH, "temp")

logging.basicConfig(format = "%(message)s")

logger = logging.getLogger("newton-lsp")
logger.setLevel(logging.INFO)


builtins.BASE_PATH = BASE_PATH
builtins.TEMP_PATH = TEMP_PATH
builtins.logger    = logger
