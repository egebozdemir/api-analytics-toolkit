import dataclasses
from enum import Enum
from typing import Type
from src.model.config.compare_script_config import CompareScriptConfig
from src.model.config.export_script_config import ExportScriptConfig
from src.model.config.loader_script_config import LoaderScriptConfig
from src.script.comparer import Comparer
from src.script.exporter import Exporter
from src.script.loader import Loader


class Script(Enum):
    COMPARER = 'comparer'
    EXPORTER = 'exporter'
    LOADER = 'loader'

    @staticmethod
    def get_script_config(script: str) -> dataclasses:
        if script == Script.COMPARER.value:
            return CompareScriptConfig

        if script == Script.EXPORTER.value:
            return ExportScriptConfig

        if script == Script.LOADER.value:
            return LoaderScriptConfig

        raise ValueError(f"No script config defined for given script name: {script}")

    @staticmethod
    def get_script_class(script: str) -> Type:
        if script == Script.COMPARER.value:
            return Comparer

        if script == Script.EXPORTER.value:
            return Exporter

        if script == Script.LOADER.value:
            return Loader

        raise ValueError(f"No script class defined for given script name: {script}")
