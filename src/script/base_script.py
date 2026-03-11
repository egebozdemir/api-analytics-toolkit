from abc import abstractmethod


class BaseScript:

    @staticmethod
    @abstractmethod
    def handler():
        pass
