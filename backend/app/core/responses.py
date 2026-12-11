def success(data=None, message: str = "Operation successful") -> dict:
    return {"success": True, "message": message, "data": data}
