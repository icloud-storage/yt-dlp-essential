import atexit
import os
import shutil
import tempfile

# tests must never write into the real settings folder
_config = tempfile.mkdtemp(prefix='essn-test-config-')
os.environ['YTES_CONFIG_DIR'] = _config
atexit.register(shutil.rmtree, _config, True)
