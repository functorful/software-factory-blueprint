"""The Java part of the check (0265 decision 3, 0266): from the parsed class listings of a tree to its rows.

A class is `javap.parse(...)` of one class file, with `"file"` added by the caller: the source file the class came from, as a
path of the tree. Direct rows are uses of the JDK and of tagged libraries. Followed rows are the uses a method reaches through
the product's own methods.

What is simpler here than 0266 says: a call to a method of the product reaches every method of the product with that name
and descriptor in any class, not only in the subtypes of the class named. That can only add rows.
"""

NETWORK, PROCESS, FILES, DYNAMIC, CREDENTIALS = "network", "process", "files", "dynamic-code", "credentials"
CALL, ATTRIBUTE, HANDLE = "call", "attribute", "handle"
ANY = "*"

# (owner or package prefix ending in "/", member or ANY) -> capability. The most specific entry wins: owner and member,
# then owner and ANY, then the longest package prefix. `None` takes a member or a class out of a wider entry.
JDK = {
    ("java/net/", ANY): NETWORK, ("java/net/http/", ANY): NETWORK, ("javax/net/", ANY): NETWORK, ("java/rmi/", ANY): NETWORK,
    ("javax/naming/", ANY): NETWORK, ("sun/net/", ANY): NETWORK, ("com/sun/net/", ANY): NETWORK,
    ("java/net/URI", ANY): None, ("java/net/URLEncoder", ANY): None, ("java/net/URLDecoder", ANY): None,
    ("java/net/IDN", ANY): None, ("java/net/URISyntaxException", ANY): None, ("java/net/MalformedURLException", ANY): None,
    ("java/net/URLClassLoader", ANY): DYNAMIC,
    ("java/nio/channels/SocketChannel", ANY): NETWORK, ("java/nio/channels/ServerSocketChannel", ANY): NETWORK,
    ("java/nio/channels/DatagramChannel", ANY): NETWORK, ("java/nio/channels/AsynchronousSocketChannel", ANY): NETWORK,
    ("java/nio/channels/AsynchronousServerSocketChannel", ANY): NETWORK,

    ("java/lang/ProcessBuilder", ANY): PROCESS, ("java/lang/Process", ANY): PROCESS, ("java/lang/ProcessHandle", ANY): PROCESS,
    ("java/lang/Runtime", "exec"): PROCESS, ("java/lang/Runtime", "halt"): PROCESS,

    ("java/nio/file/Files", ANY): FILES, ("java/nio/file/FileSystems", ANY): FILES, ("java/nio/channels/FileChannel", ANY): FILES,
    ("java/nio/channels/AsynchronousFileChannel", ANY): FILES,
    ("java/io/FileInputStream", ANY): FILES, ("java/io/FileOutputStream", ANY): FILES, ("java/io/FileReader", ANY): FILES,
    ("java/io/FileWriter", ANY): FILES, ("java/io/RandomAccessFile", ANY): FILES, ("java/util/zip/ZipFile", ANY): FILES,
    ("java/util/jar/JarFile", ANY): FILES, ("java/util/prefs/", ANY): FILES, ("java/util/logging/FileHandler", ANY): FILES,
    **{("java/io/File", member): FILES for member in (
        "delete", "deleteOnExit", "createNewFile", "createTempFile", "mkdir", "mkdirs", "renameTo", "list", "listFiles",
        "exists", "isFile", "isDirectory", "length", "lastModified", "canRead", "canWrite", "canExecute", "setReadable",
        "setWritable", "setExecutable", "setLastModified", "setReadOnly", "listRoots", "getCanonicalPath", "getCanonicalFile")},
    **{("java/nio/file/Path", member): FILES for member in ("toRealPath", "register")},

    ("java/lang/reflect/", ANY): DYNAMIC, ("java/lang/ClassLoader", ANY): DYNAMIC, ("javax/script/", ANY): DYNAMIC,
    ("java/util/ServiceLoader", ANY): DYNAMIC, ("java/io/ObjectInputStream", ANY): DYNAMIC, ("javax/tools/", ANY): DYNAMIC,
    ("java/lang/instrument/", ANY): DYNAMIC, ("jdk/jshell/", ANY): DYNAMIC, ("java/beans/XMLDecoder", ANY): DYNAMIC,
    ("java/lang/invoke/MethodHandles$Lookup", ANY): DYNAMIC, ("java/lang/invoke/MethodHandle", ANY): DYNAMIC,
    ("java/lang/System", "load"): DYNAMIC, ("java/lang/System", "loadLibrary"): DYNAMIC,
    ("java/lang/Runtime", "load"): DYNAMIC, ("java/lang/Runtime", "loadLibrary"): DYNAMIC,
    ("java/lang/Thread", "setContextClassLoader"): DYNAMIC, ("java/lang/Thread", "getContextClassLoader"): DYNAMIC,
    **{("java/lang/Class", member): DYNAMIC for member in (
        "forName", "newInstance", "getMethod", "getMethods", "getDeclaredMethod", "getDeclaredMethods", "getConstructor",
        "getConstructors", "getDeclaredConstructor", "getDeclaredConstructors", "getField", "getFields", "getDeclaredField",
        "getDeclaredFields", "getClassLoader", "getResource", "getResourceAsStream")},

    ("java/lang/System", "getenv"): CREDENTIALS, ("java/security/KeyStore", ANY): CREDENTIALS,
    ("javax/security/auth/", ANY): CREDENTIALS, ("java/net/Authenticator", ANY): CREDENTIALS,
    ("java/net/PasswordAuthentication", ANY): CREDENTIALS,
}
# Libraries, tagged by hand (0265 decision 3): the ones glacier-backup and the two Java histories use.
LIBRARIES = {
    ("software/amazon/awssdk/", ANY): NETWORK, ("software/amazon/awssdk/auth/", ANY): CREDENTIALS,
    ("software/amazon/awssdk/regions/", ANY): None, ("software/amazon/awssdk/core/exception/", ANY): None,
    ("software/amazon/awssdk/services/s3/model/", ANY): None,
    ("org/yaml/snakeyaml/", ANY): None, ("picocli/", ANY): None, ("com/google/re2j/", ANY): None,
}
TABLE = {**JDK, **LIBRARIES}
PREFIXES = sorted((key for key in TABLE if key[0].endswith("/")), key=lambda key: len(key[0]), reverse=True)
LAMBDA = "lambda$"


def capability(owner: str, member: str) -> str:
    """The capability of a member of a class outside the product, or `""`."""
    for key in ((owner, member), (owner, ANY)):
        if key in TABLE:
            return TABLE[key] or ""
    for prefix in PREFIXES:
        if owner.startswith(prefix[0]):
            return TABLE[prefix] or ""
    return ""


def _holder(name: str) -> str:
    """The method a compiler-made lambda method is counted to: `lambda$run$0` belongs to `run`."""
    while name.startswith(LAMBDA):
        name = name[len(LAMBDA):].rpartition("$")[0] or name
        if name == "new":
            return "<init>"
        if name == "static":
            return "<clinit>"
    return name


def _unit(cls: dict, method: dict) -> str:
    return f"{cls['class'].rpartition('/')[2]}.{_holder(method['name'])}"


def rows(classes: list[dict]) -> list[dict]:
    """Every use in a tree: the direct ones, and with `"followed": True` the ones reached through the product's methods.
    A followed row says in `from` which file holds the use it reaches."""
    product = {cls["class"] for cls in classes}
    handles = {cls["class"]: {entry["index"]: entry["handles"] for entry in cls.get("bootstrap", [])} for cls in classes}
    direct: dict[tuple, list[dict]] = {}  # (class, unit) -> its direct rows
    calls: dict[tuple, list[tuple]] = {}  # (class, unit) -> (owner, name, descriptor, line) of calls to the product
    by_signature: dict[tuple, set[tuple]] = {}  # (name, descriptor) -> the (class, unit) that define it
    files = {}
    for cls in classes:
        for method in cls["methods"]:
            here = (cls["class"], _unit(cls, method))
            files[here] = cls["file"]
            direct.setdefault(here, [])
            calls.setdefault(here, [])
            if not method["name"].startswith(LAMBDA):
                by_signature.setdefault((method["name"], method["descriptor"]), set()).add(here)
            for ref in method["refs"]:
                used = [(ref["owner"], ref["name"], ref["descriptor"], CALL if "Method" in ref["kind"] else ATTRIBUTE)] \
                    if ref["kind"] in ("Method", "InterfaceMethod", "Field") else \
                    [(h["owner"], h["name"], h["descriptor"], HANDLE) for h in handles[cls["class"]].get(ref.get("bootstrap"), [])] \
                    if ref["kind"] == "InvokeDynamic" else []
                for owner, name, descriptor, how in used:
                    if owner in product:
                        if owner == cls["class"] and name.startswith(LAMBDA):
                            continue  # the lambda's body is already counted to this unit
                        calls[here].append((owner, name, descriptor, ref["line"]))
                        continue
                    found = capability(owner, name)
                    if found:
                        target = f"{owner.replace('/', '.')}.{name}" + (f" {ref['constant']}" if ref.get("constant") else "")
                        direct[here].append({"capability": found, "file": cls["file"], "unit": here[1], "line": ref["line"],
                                             "how": how, "target": target})
    parents = {cls["class"]: [name for name in cls.get("supers", []) if name in product] for cls in classes}
    children: dict[str, list[str]] = {}
    for child, above in parents.items():
        for parent in above:
            children.setdefault(parent, []).append(child)

    def family(owner: str) -> set[str]:
        """The classes a call on `owner` can land in: the owner, what it inherits from, and everything below it."""
        found, todo = set(), [owner]
        while todo:  # downwards: an override in any subtype
            name = todo.pop()
            if name not in found:
                found.add(name)
                todo += children.get(name, [])
        todo = list(parents.get(owner, []))
        while todo:  # upwards: the method may be inherited
            name = todo.pop()
            if name not in found:
                found.add(name)
                todo += parents.get(name, [])
        return found

    families: dict[str, set[str]] = {}

    def callees(owner: str, name: str, descriptor: str) -> list[tuple]:
        if owner not in families:
            families[owner] = family(owner)
        return [there for there in by_signature.get((name, descriptor), ()) if there[0] in families[owner]]

    out = [row for found in direct.values() for row in found]
    for here in direct:
        seen, reached, stack = {here}, {}, []
        for owner, name, descriptor, line in calls[here]:
            stack += [(there, line) for there in callees(owner, name, descriptor)]
        while stack:
            there, line = stack.pop()
            if there in seen:
                continue
            seen.add(there)
            for row in direct[there]:
                reached.setdefault((row["capability"], row["target"]), (line, row["file"]))
            for owner, name, descriptor, _line in calls[there]:
                stack += [(further, line) for further in callees(owner, name, descriptor)]
        own = {(row["capability"], row["target"]) for row in direct[here]}
        out += [{"capability": found, "file": files[here], "unit": here[1], "line": line, "how": CALL, "target": target,
                 "followed": True, "from": origin} for (found, target), (line, origin) in reached.items() if (found, target) not in own]
    unique = {(r["file"], r["line"], r["capability"], r["target"], r["unit"], bool(r.get("followed"))): r for r in out}
    return [unique[key] for key in sorted(unique)]
