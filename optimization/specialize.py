"""Specialize typed byte and block parameters into earlier MAB1 definitions."""


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def specialize(plan):
    declarations = plan.get("declare", [])
    check(isinstance(declarations, list), "expected declaration list")
    concrete, templates, cache, emitted = set(), {}, {}, []
    budget = 65536

    def lower(body, env):
        nonlocal budget
        check(isinstance(body, list) and len(body) <= budget, "specialization limit")
        budget -= len(body)
        result = []
        for op in body:
            if not isinstance(op, list):
                result.append(op)
                continue
            values = []
            for arg in op[1:]:
                if isinstance(arg, str) and arg.startswith("$"):
                    check(arg[1:] in env, "unbound parameter")
                    arg = env[arg[1:]]
                values.append(arg)
            if op[:1] != ["apply"]:
                result.append(op[:1]+values)
                continue
            check(values and isinstance(values[0], str) and values[0] in templates,
                  "unknown template")
            name, *args = values
            params, instructions = templates[name]
            check(len(params) == len(args), "wrong arity")
            bindings = {}
            for (var, kind), arg in zip(params, args):
                valid = (type(arg) is int and 0 <= arg < 256 if kind == "byte"
                         else isinstance(arg, str) and arg in concrete)
                check(valid, "wrong argument type")
                bindings[var] = arg
            key = (name, *args)
            if key not in cache:
                body2 = lower(instructions, bindings)
                label = f"@{len(cache)}"
                cache[key] = label
                emitted.append(dict(name=label, body=body2))
            result.append(["call", cache[key]])
        return result

    for decl in declarations:
        check(isinstance(decl, dict) and set(decl) in
              ({"name", "body"}, {"name", "body", "params"}), "invalid declaration")
        name, body = decl["name"], decl["body"]
        check(isinstance(name, str) and name and name[0] not in "$@" and
              name not in concrete and name not in templates, "invalid or duplicate name")
        check(isinstance(body, list) and body, "empty body")
        if "params" in decl:
            params = decl["params"]
            check(isinstance(params, list) and params, "expected parameter list")
            variables = {}
            for pair in params:
                check(isinstance(pair, list) and len(pair) == 2, "expected [name, type]")
                var, kind = pair
                check(isinstance(var, str) and var.isidentifier() and var not in variables
                      and kind in ("byte", "block"), "invalid parameter")
                variables[var] = kind
            for op in body:
                if not isinstance(op, list) or not op:
                    continue
                if op[0] in ("call", "repeat", "apply"):
                    check(len(op) >= 2 and isinstance(op[1], str), "missing callee")
                    target = op[1]
                    if op[0] == "apply":
                        check(target in templates, "template must be declared earlier")
                    else:
                        check(target in concrete or (target.startswith("$") and
                              variables.get(target[1:]) == "block"), "invalid block argument")
                for x in op[1:]:
                    if isinstance(x, str):
                        check(not x.startswith("@"), "reserved name")
                        if x.startswith("$"):
                            check(x[1:] in variables, "unbound parameter")
            templates[name] = params, body
        else:
            emitted.append(dict(name=name, body=lower(body, {})))
            concrete.add(name)
    main = lower(plan.get("main"), {})
    return dict(plan, declare=emitted, main=main), len(cache)
