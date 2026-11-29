import os
import sys

APP_NAME = "pytoexe"
APP_TITLE = "pytoexe"
APP_AUTHOR = "ETC"
APP_WEBSITE = "https://github.com/ETQWFD/pytoexe"


class UIOpenMode:
    NONE = 0
    CHROME_OR_EDGE = 1
    DEFAULT_BROWSER = 2


# Temporary directory for packaging scripts to speed up consecutive builds. Created on application start.
temporary_directory = None

# Frontend
FRONTEND_ASSET_FOLDER = os.path.join(os.path.dirname(os.path.realpath(__file__)), "web")

# Pre-defined variables by Python
DEFAULT_RECURSION_LIMIT = sys.getrecursionlimit()

# The virtual environment used by default for packaging
DEFAULT_ENV_DIR = os.path.join(os.path.expanduser("~"), ".pytoexe", "venv")

# Where the run logs are kept
LOG_DIR = os.path.join(os.path.expanduser("~"), ".pytoexe", "logs")

# Argument-influenced configuration
package_filename = None
ui_open_mode = UIOpenMode.CHROME_OR_EDGE
supplied_ui_configuration = None
default_output_directory = os.path.abspath("output")
language_hint = "zh"
