class ErrorTemporal(Exception):
    """Algo ha fallado, pero puede funcionar más tarde. El mensaje se enseña en el panel."""


class ErrorDefinitivo(Exception):
    """Repetirlo no lo arregla. El mensaje se enseña en el panel."""
