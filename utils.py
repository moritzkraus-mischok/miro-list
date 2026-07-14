def nested_value(obj, outer_key, inner_key, default=""):
    nested = obj.get(outer_key)
    if not nested:
        return default
    return nested.get(inner_key, default)
