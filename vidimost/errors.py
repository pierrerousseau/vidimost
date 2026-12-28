"""Erreurs que Vidimost explique à l'utilisateur."""


class StartupError(Exception):
    """Empêche le démarrage ou la mise à jour de la base ; son message est affiché."""


class SpreadsheetError(Exception):
    """Empêche l'import ; son message est affiché tel quel, en français."""
