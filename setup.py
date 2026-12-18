"""Include runtime contracts and UI assets when building a wheel."""
from pathlib import Path
import shutil
from setuptools import setup
from setuptools.command.build_py import build_py

class BuildWithAssets(build_py):
    def run(self):
        super().run()
        root=Path(__file__).resolve().parent
        for name in ('config','agents','skills','web'):
            shutil.copytree(root/name,Path(self.build_lib)/'ade'/'assets'/name,dirs_exist_ok=True)
        benchmark = Path(self.build_lib) / 'ade' / 'assets' / 'evals' / 'cases.json'
        benchmark.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / 'evals' / 'cases.json', benchmark)

setup(cmdclass={'build_py':BuildWithAssets})
