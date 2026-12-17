UV_VERSION = "0.13.13"
UV_ARCHIVES = {  # platform key -> (asset name, sha256)
    ("Darwin", "arm64"): (
        "uv-aarch64-apple-darwin.tar.gz",
        "9e859ab62a9ad9a37ad8f33bb6982fd1529f1d6cd166355b77eb30fec703a5e5",
    ),
    ("Darwin", "x86_64"): (
        "uv-x86_64-apple-darwin.tar.gz",
        "3d03adbdd9f943190a6cc21042396d084f5389a2f2fdeea947616ed8f39d90f5",
    ),
    ("Linux", "arm64"): (
        "uv-aarch64-unknown-linux-musl.tar.gz",
        "f6eab0649a3544e687ef5ecacac27130054fbbb53251f9bc97302bd10cd95fbe",
    ),
    ("Linux", "x86_64"): (
        "uv-x86_64-unknown-linux-musl.tar.gz",
        "926d1122d4033fc7ff0d710d65430d98fdb2fad1fd527ee7fb78ad244910a271",
    ),
}
