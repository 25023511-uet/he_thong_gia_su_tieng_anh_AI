class AppError(Exception):
    def __init__(self, message: str, error_code: str="APP_ERR"):
        super().__init__(message)
        self.message=message
        self.error_code=error_code
class ValidationError(AppError):
    def __init__(self, message: str):
        super().__init__(message,error_code="VALIDATION_ERR")
class EntityNotFound(AppError):
    def __init__(self, message:str):
        super().__init__(message, error_code="NOT_FOUND")
class GraphCycleError(AppError):
    def __init__(self, message:str):
        super().__init__(message, error_code="GRAPH_CYCLE_ERR")
