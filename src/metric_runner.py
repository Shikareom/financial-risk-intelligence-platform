def run_metric(function, *args):

    try:
        value = function(*args)

        if value is None:
            return {
                "status": "unavailable",
                "value": None,
                "reason": "Missing input or unsupported calculation baseline."
            }

        return {
            "status": "analyzed",
            "value": value,
            "reason": None
        }

    except ValueError as error:
        return {
            "status": "invalid_input",
            "value": None,
            "reason": str(error)
        }