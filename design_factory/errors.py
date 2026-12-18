class FactoryError(Exception):
    """Base class for expected, user-facing factory errors."""


class ConfigurationError(FactoryError):
    pass


class PolicyError(FactoryError):
    pass


class BudgetError(FactoryError):
    pass


class SkillLoadError(FactoryError):
    pass
