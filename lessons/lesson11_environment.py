import sys
import pytest

print("Python版本：",sys.version.split()[0])
print("解释器版本：",sys.executable)
print("pytest版本：",pytest.__version__)