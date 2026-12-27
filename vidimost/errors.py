"""Erreurs que Vidimost explique à l'utilisateur."""


class StartupError(Exception):
    """Empêche le démarrage ; son message est affiché tel quel, en français."""


class SpreadsheetError(Exception):
    """Empêche l'import ; son message est affiché tel quel, en français."""
