class DomainError(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class RessourceIntrouvable(DomainError):
    pass


class ConflitMetier(DomainError):
    pass


class AccesRefuse(DomainError):
    pass


class EmailDejaUtilise(DomainError):
    pass
