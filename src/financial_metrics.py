import math

#re-usable validation function 
def validate_number(value, name):

    if value is None:
        return

    if isinstance(value, bool):
        raise ValueError(f"{name} cannot be a boolean.")

    if not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number.")

    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number.")


#revenue growth
def percentage_change(previous, current):

    validate_number(previous, "Previous value")
    validate_number(current, "Current value")

    if previous is None or current is None:
        return None

    if previous <= 0:
        return None
    #
    change = ((current - previous) / previous) * 100

    return round(change, 2)



def safe_ratio(numerator, denominator, multiplier=1):

    validate_number(numerator, "Numerator")
    validate_number(denominator, "Denominator")

    if numerator is None or denominator is None:
        return None

    if denominator <= 0:
        return None

    result = (numerator / denominator) * multiplier

    return round(result, 2)



def profit_margin(net_profit, revenue):
    return safe_ratio(net_profit, revenue, 100)


def debt_to_assets(total_debt, total_assets):
    return safe_ratio(total_debt, total_assets, 100)


def current_ratio(current_assets, current_liabilities):
    return safe_ratio(current_assets, current_liabilities)

