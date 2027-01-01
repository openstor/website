"""Execute documented shell examples with a recording Docker stub, never a daemon."""
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
import yaml
import unittest
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
USER = "docs-test-admin"
PASSWORD = "docs-test-password-not-for-deployment"


def shell_blocks(text):
    return re.findall(r"^```sh\n(.*?)^```", text, re.MULTILINE | re.DOTALL)


class DockerDocumentationTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.temp = Path(self.directory.name)
        self.record = self.temp / "docker-call.json"
        docker = self.temp / "docker"
        docker.write_text(
            "#!" + sys.executable + "\n"
            "import json, os, pathlib, sys\n"
            "pathlib.Path(os.environ['DOC_TEST_RECORD']).write_text(json.dumps({"
            "'args': sys.argv[1:], 'user': os.environ.get('OPENSTOR_ROOT_USER'), "
            "'password': os.environ.get('OPENSTOR_ROOT_PASSWORD')}))\n",
            encoding="utf-8",
        )
        docker.chmod(0o755)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("OPENSTOR_")}
        self.env.update(PATH=str(self.temp) + os.pathsep + os.environ.get("PATH", ""),
                        DOC_TEST_RECORD=str(self.record))
        text = (ROOT / "content/topics/erasure.md").read_text(encoding="utf-8")
        blocks = [block for block in shell_blocks(text) if "docker run " in block]
        self.assertEqual(len(blocks), 1, "expected one executable erasure Docker example")
        self.example = blocks[0]

    def execute(self, credentials=None, shell="sh"):
        self.record.unlink(missing_ok=True)
        return subprocess.run([shell, "-eu", "-c", self.example], cwd=self.temp,
                              env=dict(self.env, **(credentials or {})),
                              text=True, capture_output=True, timeout=10)

    def configured_call(self, shell="sh"):
        result = self.execute({"OPENSTOR_ROOT_USER": USER, "OPENSTOR_ROOT_PASSWORD": PASSWORD}, shell)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(self.record.read_text(encoding="utf-8"))

    def test_erasure_passes_configured_credentials(self):
        call = self.configured_call()
        args = call["args"]
        variables = [args[i + 1] for i, arg in enumerate(args[:-1]) if arg == "-e"]
        self.assertIn("OPENSTOR_ROOT_USER", variables)
        self.assertIn("OPENSTOR_ROOT_PASSWORD", variables)
        self.assertEqual(call["user"], USER)
        self.assertEqual(call["password"], PASSWORD)
        self.assertNotIn("OPENSTOR_ALLOW_DEFAULT_CREDENTIALS", self.example)

    def test_erasure_requires_both_credentials_before_docker(self):
        for credentials in ({}, {"OPENSTOR_ROOT_USER": USER},
                            {"OPENSTOR_ROOT_PASSWORD": PASSWORD},
                            {"OPENSTOR_ROOT_USER": USER, "OPENSTOR_ROOT_PASSWORD": ""}):
            with self.subTest(credentials=list(credentials)):
                result = self.execute(credentials)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(self.record.exists(), "Docker must not be called without credentials")
                self.assertNotIn(PASSWORD, result.stdout + result.stderr)

    def test_erasure_keeps_eight_volumes_and_literal_range(self):
        for shell in ("sh", "bash"):
            with self.subTest(shell=shell):
                args = self.configured_call(shell)["args"]
                volumes = [args[i + 1] for i, arg in enumerate(args[:-1]) if arg == "-v"]
                self.assertEqual(volumes, [f"/mnt/data{i}:/data{i}" for i in range(1, 9)])
                self.assertEqual(args[-2:], ["server", "/data{1...8}"])

    def test_erasure_publishes_only_to_loopback(self):
        args = self.configured_call()["args"]
        ports = [args[i + 1] for i, arg in enumerate(args[:-1]) if arg == "-p"]
        self.assertEqual(ports, ["127.0.0.1:9000:9000"])


class ModernDocumentationContractTests(unittest.TestCase):
    """Pin the modern S3 compatibility, limits, event-hold, and migration contract."""

    def read(self, name):
        return (ROOT / "content/topics" / name).read_text(encoding="utf-8")

    def assertContainsAll(self, text, needles, label):
        for needle in needles:
            with self.subTest(label=label, needle=needle):
                self.assertIn(needle, text)

    def test_limits_and_console_boundaries(self):
        text = self.read("limits.md")
        self.assertContainsAll(text, [
            "50 TB", "50,000,000,000,000", "45.474735 TiB",
            "5 TiB", "5 GiB", "10,000 parts", "53,687,091,200,000",
            "session", "Object Lock", "event hold", "replication",
            "412", "delete marker", "CRC64NVME", "diagnostic",
        ], "limits.md")
        self.assertIn("/topics/s3-api-compatibility/", text)

    def test_compatibility_page_contract(self):
        text = self.read("s3-api-compatibility.md")
        self.assertContainsAll(text, [
            "CRC32", "CRC32C", "CRC64NVME", "SHA1", "SHA256", "SHA512",
            "MD5", "XXHASH3", "XXHASH64", "XXHASH128",
            "COMPOSITE", "FULL_OBJECT", "CRC64NVME",
            "50,000,000,000,000", "5 TiB", "5 GiB", "10,000",
            "STREAMING-UNSIGNED-PAYLOAD-TRAILER",
            "STREAMING-AWS4-HMAC-SHA256-PAYLOAD-TRAILER",
            "If-None-Match", "If-Match", "CompleteMultipartUpload",
            "DeleteObject", "DeleteObjects", "412",
            "GetObjectAttributes", "GetPart", "ListDirectoryBuckets",
            "X-OpenStor-Internal-s3-event-hold-v1",
            "S3 Express", "KMS", "annotations",
            "diagnostic only", "not required",
        ], "s3-api-compatibility.md")

    def test_event_hold_and_retention_contract(self):
        text = self.read("retention.md")
        self.assertContainsAll(text, [
            "EventHold", "x-amz-object-lock-event-hold",
            "x-amz-object-lock-event-hold-duration-days",
            "x-amz-object-lock-event-hold-duration-years",
            "s3:object-lock-event-hold",
            "s3:object-lock-event-hold-duration-days",
            "36,500", "100 years", "365 days",
            "X-OpenStor-Internal-s3-event-hold-v1",
            "OFF", "high-water", "replication",
        ], "retention.md")

    def test_versioning_and_conditional_delete_contract(self):
        versioning = self.read("versioning.md")
        self.assertContainsAll(versioning, [
            "CreateMultipartUpload", "UploadPart", "UploadPartCopy",
            "ListParts", "AbortMultipartUpload", "ListMultipartUploads",
            "ConditionalRequestConflict", "409",
            "DeleteMarker", "412",
        ], "versioning.md")
        limits = self.read("limits.md")
        self.assertContainsAll(limits, [
            "current delete marker", "412", "ETag` plus `VersionId",
        ], "limits.md")

    def test_migrator_modern_metadata_contract(self):
        text = self.read("migrator.md")
        self.assertContainsAll(text, [
            "x-minio-internal-crc", "x-minio-internal-s3-checksum-v1",
            "x-minio-internal-s3-part-checksums-v1",
            "x-minio-internal-s3-upload-identity-v1",
            "x-minio-internal-s3-logical-parts-v1",
            "x-minio-internal-s3-event-hold-v1",
            "X-OpenStor-Internal-S3-Logical-Parts-V1",
            "X-OpenStor-Internal-s3-event-hold-v1",
            "TargetFormatVersion", "not verified",
        ], "migrator.md")


    def test_xml_integrity_scope_is_exactly_four_endpoints(self):
        en = self.read("s3-api-compatibility.md")
        zh = self.read("zh-cn-s3-api-compatibility.md")
        en_flat = re.sub(r"\s+", " ", en)
        zh_flat = re.sub(r"\s+", " ", zh).replace("、 ", "、")
        self.assertIn(
            "`DeleteObjects`, `PutObjectRetention`, `PutObjectLegalHold`, and `PutBucketLifecycle` accept",
            en_flat,
        )
        self.assertIn("Other XML configuration endpoints were not broadened", en_flat)
        for needle in ["PutBucketVersioning", "PutBucketLifecycle", "CompleteMultipartUpload"]:
            self.assertIn(needle, en)
        self.assertNotIn("and the other XML configuration endpoints", en)
        self.assertNotIn("other XML configuration endpoints accept", en)
        self.assertIn(
            "仅 `DeleteObjects`、`PutObjectRetention`、`PutObjectLegalHold` 与 `PutBucketLifecycle` 四个端点接受",
            zh_flat,
        )
        self.assertIn("其他 XML 配置端点未被扩展", zh_flat)
        for needle in ["PutBucketVersioning", "PutBucketLifecycle", "CompleteMultipartUpload"]:
            self.assertIn(needle, zh)
        self.assertNotIn("等 XML 配置端点接受", zh)

    def test_chinese_compatibility_content(self):
        zh = self.read("zh-cn-s3-api-compatibility.md")
        self.assertContainsAll(zh, [
            "CRC32", "CRC32C", "CRC64NVME", "SHA1", "SHA256", "SHA512",
            "MD5", "XXHASH3", "XXHASH64", "XXHASH128",
            "50,000,000,000,000", "5 TiB", "5 GiB", "10,000",
            "STREAMING-UNSIGNED-PAYLOAD-TRAILER",
            "STREAMING-AWS4-HMAC-SHA256-PAYLOAD-TRAILER",
            "GetObjectAttributes", "GetPart", "DeleteMarker", "412",
            "X-OpenStor-Internal-s3-event-hold-v1",
            "S3 Express", "KMS", "注解", "诊断",
        ], "zh-cn-s3-api-compatibility.md")

    def test_availability_caveat_for_sdk_cli_claims(self):
        for page in ("cli-sdk.md", "s3-api-compatibility.md"):
            text = re.sub(r"\s+", " ", self.read(page))
            self.assertContainsAll(text, [
                "feature commits",
                "pinned by the applications as Go commit pseudo-versions",
                "`go.sum`",
            ], page)
        for page in ("zh-cn-cli-sdk.md", "zh-cn-s3-api-compatibility.md"):
            text = re.sub(r"\s+", "", self.read(page))
            for needle in ("功能提交", "提交伪版本", "go.sum"):
                with self.subTest(label=page, needle=needle):
                    self.assertIn(needle, text)
        self.assertNotIn("Current OpenStor CLI/Console and OpenStor SDK v8 support", self.read("cli-sdk.md"))
        self.assertNotIn("Recent OpenStor SDK v8", self.read("s3-api-compatibility.md"))
        self.assertNotIn("新版 OpenStor SDK v8 提供", self.read("zh-cn-s3-api-compatibility.md"))

    def test_internal_library_dependency_model_bilingual(self):
        en_releasing = re.sub(r"\s+", " ", self.read("releasing.md"))
        self.assertContainsAll(en_releasing, [
            "`openstor-sdk` and `openstor-kits` are internal libraries",
            "no independent release tags, artifacts, images, or release workflow",
            "CI on `main` is their release gate",
            "Go commit pseudo-versions",
            "tested SDK and kits commits",
            "fresh empty `GOMODCACHE`",
            "`go.sum`",
            "RELEASE.YYYY-MM-DDTHH-MM-SSZ",
            "github.com/openstor/openstor-sdk/v8",
        ], "releasing.md")
        zh_releasing = re.sub(r"\s+", "", self.read("zh-cn-releasing.md"))
        for needle in (
            "`openstor-sdk`与`openstor-kits`是内部库",
            "没有独立的发布标签、构建产物、镜像或发布流程",
            "分支CI是发布门禁",
            "Go提交伪版本",
            "经过测试的SDK与kits提交",
            "全新的空`GOMODCACHE`",
            "go.sum",
            "RELEASE.YYYY-MM-DDTHH-MM-SSZ",
            "github.com/openstor/openstor-sdk/v8",
        ):
            with self.subTest(label="zh-cn-releasing.md", needle=needle):
                self.assertIn(needle, zh_releasing)
        for page in ("cli-sdk.md", "release-promotion.md"):
            text = re.sub(r"\s+", " ", self.read(page))
            self.assertContainsAll(text, [
                "internal libraries", "Go commit pseudo-versions",
                "fresh empty `GOMODCACHE`", "independent release tags",
            ], page)
        for page in ("zh-cn-cli-sdk.md", "zh-cn-release-promotion.md"):
            text = re.sub(r"\s+", "", self.read(page))
            for needle in ("内部库", "提交伪版本", "全新的空`GOMODCACHE`", "没有独立"):
                with self.subTest(label=page, needle=needle):
                    self.assertIn(needle, text)

    def test_migrator_context_invariants_bilingual(self):
        en = self.read("migrator.md")
        zh = self.read("zh-cn-migrator.md")
        self.assertContainsAll(en, [
            "Object Lock enabled", "unversioned form", "literal `null` form",
            "physical part layout", "part 1 covering the whole logical object size",
            "internal `actual-size`", "decrypted size",
        ], "migrator.md")
        self.assertContainsAll(zh, [
            "Object Lock", "未启用版本控制", "字面 `null`",
            "物理分片布局", "第 1 片覆盖整个逻辑对象大小",
            "内部 `actual-size`", "解密后大小",
        ], "zh-cn-migrator.md")

    def test_migrator_introduction_lists_public_packages_and_zh_marker_wording(self):
        en = self.read("migrator.md")
        zh = self.read("zh-cn-migrator.md")
        for package in ("pkg/osxl", "pkg/migration", "pkg/s3/checksum", "pkg/bucket/object/lock"):
            with self.subTest(lang="en", package=package):
                self.assertIn(f"`{package}`", en.split("## Supported source matrix")[0])
            with self.subTest(lang="zh", package=package):
                self.assertIn(f"`{package}`", zh.split("## 支持的源部署矩阵")[0])
        self.assertNotIn("带标记的压缩状态", zh)
        self.assertIn("带标记的合并状态", zh)

    def test_bilingual_navigation_pair(self):
        nav = (ROOT / "_data/nav.yml").read_text(encoding="utf-8")
        self.assertIn("en: s3-api-compatibility", nav)
        self.assertIn("zh: zh-cn-s3-api-compatibility", nav)
        self.assertTrue((ROOT / "content/topics/zh-cn-s3-api-compatibility.md").is_file())


class ComposeQuickstartContractTests(unittest.TestCase):
    ASSETS = ROOT / "static/docs-assets/quickstart/console"
    ASSET_URLS = [
        "/docs-assets/quickstart/console/compose.full.yaml",
        "/docs-assets/quickstart/console/env.example",
        "/docs-assets/quickstart/console/scripts/certs-init.sh",
        "/docs-assets/quickstart/console/scripts/iam-init.sh",
        "/docs-assets/quickstart/console/scripts/console-policy.json",
    ]

    def read(self, name):
        return (ROOT / "content/topics" / name).read_text(encoding="utf-8")

    def asset(self, name):
        return (self.ASSETS / name).read_text(encoding="utf-8")

    def test_bilingual_quickstart_pages_and_nav(self):
        nav = (ROOT / "_data/nav.yml").read_text(encoding="utf-8")
        self.assertIn("en: quickstart", nav)
        self.assertIn("zh: zh-cn-quickstart", nav)
        for page in ("quickstart.md", "zh-cn-quickstart.md"):
            with self.subTest(page=page):
                text = self.read(page)
                self.assertTrue((ROOT / "content/topics" / page).is_file())
                for needle in [
                    "compose.full.yaml", ".env.example", "docker compose",
                    "https://localhost:9445/openstor/console/",
                    "https://localhost:9444", "certs-init:/certs/ca.crt",
                    "--console-address", "OPENSTOR_CONSOLE_PUBLIC_URL",
                    "OPENSTOR_CONSOLE_S3_PUBLIC_URL",
                ]:
                    self.assertIn(needle, text)
                self.assertIn(
                    "/topics/zh-cn-dashboard/" if page.startswith("zh") else "/topics/dashboard/",
                    text,
                )
                for url in self.ASSET_URLS:
                    self.assertIn(url, text)
                self.assertNotIn("ghcr.io/openstor/" + "dashboard", text)

    def test_homepage_links_server_console_quickstart_and_console(self):
        en = (ROOT / "content/_index.md").read_text(encoding="utf-8")
        zh = (ROOT / "content/zh-cn/_index.md").read_text(encoding="utf-8")
        for text, lang in ((en, "en"), (zh, "zh")):
            with self.subTest(lang=lang):
                self.assertIn("/topics/quickstart/" if lang == "en" else "/topics/zh-cn-quickstart/", text)
                self.assertIn("/topics/dashboard/" if lang == "en" else "/topics/zh-cn-dashboard/", text)
                self.assertIn("compose.full.yaml", text)
                self.assertIn("https://localhost:9445/openstor/console/", text)
                self.assertNotIn("ghcr.io/openstor/" + "dashboard", text)

    def test_console_and_docker_pages_link_quickstart(self):
        en_quick = "/topics/quickstart/"
        zh_quick = "/topics/zh-cn-quickstart/"
        for page in ("dashboard.md", "docker.md", "docker-compose.md"):
            with self.subTest(page=page):
                self.assertIn(en_quick, self.read(page))
        for page in ("zh-cn-dashboard.md", "zh-cn-docker.md", "zh-cn-orchestration-docker-compose.md"):
            with self.subTest(page=page):
                self.assertIn(zh_quick, self.read(page))

    def test_console_pages_document_management_listener_and_proxy(self):
        for page in ("dashboard.md", "zh-cn-dashboard.md"):
            text = self.read(page)
            for needle in ("--console-address", "--console-certs-dir",
                           "OPENSTOR_CONSOLE_TRUSTED_PROXIES",
                           "X-Forwarded-Proto", "X-Forwarded-Host",
                           "OPENSTOR_CONSOLE_SESSION_DURATION",
                           "OPENSTOR_IAM_MAX_SESSIONS_PER_PARENT"):
                with self.subTest(page=page, needle=needle):
                    self.assertIn(needle, text)

    def test_distributed_compose_enables_console_by_default(self):
        directory = ROOT / "static/docs-assets/orchestration/docker-compose"
        compose_text = (directory / "docker-compose.yaml").read_text(encoding="utf-8")
        compose = yaml.safe_load(compose_text)
        services = compose["services"]
        management_ports = [
            (name, port)
            for name, service in services.items()
            for port in service.get("ports", [])
            if str(port).endswith(":9001")
        ]
        self.assertEqual(management_ports, [("openstor1", "127.0.0.1:9001:9001")])
        self.assertEqual(compose_text.count("127.0.0.1:9001:9001"), 1)
        self.assertEqual(compose_text.count("--console-address"), 4)
        self.assertEqual(compose_text.count("OPENSTOR_CONSOLE_PUBLIC_URL: ${OPENSTOR_CONSOLE_PUBLIC_URL:"), 4)
        self.assertEqual(compose_text.count("OPENSTOR_CONSOLE_S3_PUBLIC_URL: ${OPENSTOR_CONSOLE_S3_PUBLIC_URL:"), 4)
        self.assertIn('OPENSTOR_CONSOLE_PUBLIC_URL:-http://127.0.0.1:9001', compose_text)
        self.assertIn('OPENSTOR_CONSOLE_S3_PUBLIC_URL:-http://127.0.0.1:9000', compose_text)

        nginx = (directory / "nginx.conf").read_text(encoding="utf-8")
        upstream = re.search(r"upstream\s+openstor\s*\{(.*?)\}", nginx, re.DOTALL)
        self.assertIsNotNone(upstream)
        servers = re.findall(r"^\s*server\s+([^;]+);", upstream.group(1), re.MULTILINE)
        self.assertEqual(servers, [f"openstor{index}:9000" for index in range(1, 5)])
        self.assertNotIn(":9001", upstream.group(1))
        for page in ("docker-compose.md", "zh-cn-orchestration-docker-compose.md"):
            text = self.read(page)
            self.assertIn("127.0.0.1:9001/openstor/console/", text)
            self.assertIn("OPENSTOR_CONSOLE_PUBLIC_URL", text)
            self.assertIn("OPENSTOR_CONSOLE_S3_PUBLIC_URL", text)

    def test_downloadable_assets_reflect_verified_flags(self):
        compose = self.asset("compose.full.yaml")
        for needle in (
            "certs-init:", "openstor:", "iam-init:",
            "ghcr.io/openstor/openstor:latest",
            "ghcr.io/openstor/openstor-cli:latest",
            "127.0.0.1:9444:9444", "127.0.0.1:9445:9445",
            "--certs-dir", "/certs/server", "--address", "\":9444\"",
            "--console-address", "\":9445\"",
            "https://localhost:9445", "https://localhost:9444",
            "OPENSTOR_CONSOLE_PUBLIC_URL", "OPENSTOR_CONSOLE_S3_PUBLIC_URL",
        ):
            self.assertIn(needle, compose)
        for stale in ("ghcr.io/openstor/" + "dashboard", "--admin-" + "address",
                      "--auth-" + "mode", "--allow-" + "writes",
                      "--s3-" + "url", "--data-" + "dir"):
            self.assertNotIn(stale, compose)
        env = self.asset("env.example")
        for needle in ("OPENSTOR_ROOT_USER=", "OPENSTOR_ROOT_PASSWORD=",
                       "CONSOLE_IAM_USER=", "CONSOLE_IAM_SECRET="):
            self.assertIn(needle, env)
        self.assertNotIn("DASHBOARD_" + "IAM_", env)
        certs = self.asset("scripts/certs-init.sh")
        for needle in ("DNS:localhost", "IP:127.0.0.1", "DNS:openstor"):
            self.assertIn(needle, certs)
        self.assertNotIn("DNS:dashboard", certs)
        iam = self.asset("scripts/iam-init.sh")
        for needle in ("openstor-cli", "admin info", "admin policy add", "admin user add", "admin policy set",
                       "--ca", "--admin-ca"):
            self.assertIn(needle, iam)
        policy = json.loads(self.asset("scripts/console-policy.json"))
        actions = [action for statement in policy["Statement"] for action in statement["Action"]]
        self.assertIn("admin:*", actions)
        self.assertIn("s3:*", actions)


class ConsoleDocumentationContractTests(unittest.TestCase):
    def read(self, name):
        return (ROOT / "content/topics" / name).read_text(encoding="utf-8")

    def test_console_architecture_and_security_contract_bilingual(self):
        needles = [
            "OpenStor Console", "Next.js/React", "rustfs/console", "v0.1.52",
            "dea797f2e4e38a1295a9612aef96d7b9d3dacda7", "openstor/console",
            "/openstor/console/", "/openstor/admin/v3/*", "/openstor/console/api/oidc/*",
            "authorize/{provider}", "backchannel-logout/{provider}",
            "/openstor/console/runtime-config.json", "Cache-Control: no-store",
            "--console-address", "--console-certs-dir",
            "OPENSTOR_CONSOLE_PUBLIC_URL", "OPENSTOR_CONSOLE_S3_PUBLIC_URL",
            "OPENSTOR_CONSOLE_SESSION_DURATION", "OPENSTOR_CONSOLE_TRUSTED_PROXIES",
            "OPENSTOR_IAM_MAX_SESSIONS_PER_PARENT", "AssumeRole", "SigV4",
            "sessionStorage", "localStorage", "IndexedDB", "history.replaceState",
            "revoke-tokens/self", "revoke-tokens/{provider}", "PKCE S256",
            "ParentKind", "ParentEpoch", "SessionGeneration", "SessionToken",
            "ProviderRevision", "Vary: Origin", "crossdomain.xml", "pod 0",
            "openstor-console-<tag>.zip", "SHA-256", "//go:embed",
            "43200", "3600", "Object Lock", "lifecycle", "replication", "ILM",
        ]
        for page in ("dashboard.md", "zh-cn-dashboard.md"):
            with self.subTest(page=page):
                text = self.read(page)
                for needle in needles:
                    with self.subTest(page=page, needle=needle):
                        self.assertIn(needle, text)

    def test_backchannel_logout_contract_bilingual(self):
        needles = [
            "Logout Token", "logout_token", "application/x-www-form-urlencoded",
            "jti", "events", "http://schemas.openid.net/event/backchannel-logout",
            "nonce", "sub", "sid", "iat", "exp", "aud", "iss",
            "43200", "ProviderRevision", "ParentEpoch", "Cache-Control: no-store",
        ]
        for page in ("dashboard.md", "zh-cn-dashboard.md"):
            with self.subTest(page=page):
                text = self.read(page)
                for needle in needles:
                    with self.subTest(page=page, needle=needle):
                        self.assertIn(needle, text)

    def test_no_legacy_standalone_dashboard_references(self):
        stale = [
            "openstor/" + "dashboard",
            "ghcr.io/openstor/" + "dashboard",
            "OPENSTOR_" + "DASHBOARD",
            "RUSTFS" + "_",
            "--admin-" + "address", "--admin-" + "certs-dir",
            "quickstart/" + "dashboard", "dashboard-" + "policy.json",
            "triple-" + "release-acceptance", "triple-" + "release",
            "triple " + "draft",
            "--auth-" + "mode", "--allow-" + "writes",
            "--s3-" + "url", "--public-" + "url",
            "--data-" + "dir", "openstor_" + "dashboard_session",
            "__Host-openstor_" + "oidc_binding",
        ]
        roots = [ROOT / "content", ROOT / "static", ROOT / "templates", ROOT / "_data"]
        for root in roots:
            for path in root.rglob("*"):
                if not path.is_file():
                    continue
                if path.suffix.lower() in (".png", ".jpg", ".svg", ".woff2"):
                    continue
                text = path.read_text(encoding="utf-8", errors="ignore")
                for needle in stale:
                    with self.subTest(path=str(path.relative_to(ROOT)), needle=needle):
                        self.assertNotIn(needle, text)


class ChartAndReleaseDocumentationContractTests(unittest.TestCase):
    def read(self, name):
        return (ROOT / "content/topics" / name).read_text(encoding="utf-8")

    def test_chart_console_requires_both_browser_origins_bilingual(self):
        en = self.read("charts.md")
        self.assertIn("Both `console.publicURL` and `console.s3PublicURL` are required whenever", en)
        self.assertIn("browser-direct S3/STS origin", en)
        self.assertIn("OIDC transactions and node-local management tasks", en)
        self.assertNotIn("Console sessions and tasks are node-local", en)
        zh = self.read("zh-cn-charts.md")
        self.assertIn("`console.publicURL` 与 `console.s3PublicURL`", zh)
        self.assertIn("启用 Console 时必须", zh)
        self.assertIn("浏览器直连的 S3/STS 源", zh)
        self.assertIn("OIDC 事务与节点本地管理任务", zh)
        self.assertNotIn("Console 会话与任务属于节点本地状态", zh)

    def test_direct_tls_console_example_has_matching_certificate_sans_bilingual(self):
        for page, heading in (
            ("charts.md", "### Direct TLS with stable browser origins"),
            ("zh-cn-charts.md", "### 使用稳定浏览器源的直连 TLS"),
        ):
            with self.subTest(page=page):
                section = self.read(page).split(heading, 1)[1]
                block = re.search(r"^```yaml\n(.*?)^```", section, re.MULTILINE | re.DOTALL)
                self.assertIsNotNone(block)
                values = yaml.safe_load(block.group(1))
                console = values["console"]
                self.assertTrue(console["enabled"])
                self.assertIn("existingSecret", values["auth"])
                dns_names = values["tls"]["certManager"]["certificate"]["dnsNames"]
                for key in ("publicURL", "s3PublicURL"):
                    self.assertIn(urlsplit(console[key]).hostname, dns_names)
                self.assertTrue(values["tls"]["enabled"])
                self.assertTrue(values["tls"]["certManager"]["enabled"])
                self.assertEqual(values["tls"]["certManager"]["mode"], "selfSigned")

    def test_console_bootstrap_fallback_and_bcl_429_match_implementation(self):
        en = self.read("dashboard.md")
        zh = self.read("zh-cn-dashboard.md")
        self.assertIn("Only a missing, malformed, non-integer, or out-of-range session duration falls back to 3600 seconds", en)
        self.assertIn("`429 Too Many Requests` with `Retry-After: 1`", en)
        self.assertIn("仅当会话有效期", zh)
        self.assertIn("`429 Too Many Requests`", zh)

    def test_release_pages_include_publish_step_without_removed_acceptance_protocol(self):
        for page in ("release-promotion.md", "zh-cn-release-promotion.md", "releasing.md", "zh-cn-releasing.md"):
            text = self.read(page)
            with self.subTest(page=page):
                self.assertIn("publish-release.yml", text)
                self.assertIn("Publish verified draft release", text)
                for stale in ("attestation", "official acceptance JSON", "官方验收 JSON", "acceptance_run_id", "attestation_sha256", "codeql.yml"):
                    self.assertNotIn(stale, text)
        self.assertIn("lint.yml", self.read("releasing.md"))
        self.assertIn("lint.yml", self.read("zh-cn-releasing.md"))

    def test_compression_env_and_cors_limits_match_server(self):
        for page in ("compression.md", "zh-cn-compression.md"):
            text = self.read(page)
            self.assertIn('export OPENSTOR_COMPRESS_ENABLE="on"', text)
            self.assertNotIn('export OPENSTOR_COMPRESS="on"', text)
        for page in ("limits.md", "zh-cn-openstor-limits.md"):
            text = self.read(page)
            self.assertIn("internal/s3api/fiber_app.go", text)
        for p in (ROOT / "content/topics").glob("*.md"):
            t = p.read_text(encoding="utf-8")
            self.assertNotIn("cors_allow_origin", t, p.name)
            self.assertNotIn("OPENSTOR_API_CORS_ALLOW_ORIGIN", t, p.name)

    def test_console_requires_an_immutable_asset_tag_without_a_runtime_gate(self):
        en = re.sub(r"\s+", " ", self.read("release-promotion.md"))
        self.assertIn("Console requires an immutable source/static-asset tag", en)
        self.assertIn("no runtime image or deployment", en)
        self.assertNotIn("does not need its own release tag", en)
        zh = self.read("zh-cn-release-promotion.md")
        self.assertIn("Console 需要不可变的源码/静态资源标签", zh)
        self.assertIn("没有运行时镜像或部署", zh)
        self.assertNotIn("不需要独立发布标签", zh)

    def test_no_removed_acme_chart_configuration_remains(self):
        roots = [ROOT / "content", ROOT / "static", ROOT / "templates", ROOT / "_data"]
        forbidden = (
            "`acme`",
            "tls.certManager.acme",
            "certManager.acme",
            "mode: acme",
            "mode=acme",
            "OPENSTOR_ACME_",
        )
        for root in roots:
            for path in root.rglob("*"):
                if not path.is_file() or path.suffix.lower() in (".png", ".jpg", ".svg", ".woff2"):
                    continue
                text = path.read_text(encoding="utf-8", errors="ignore")
                for needle in forbidden:
                    with self.subTest(path=str(path.relative_to(ROOT)), needle=needle):
                        self.assertNotIn(needle, text)


class CLIEndpointCAGuidanceTests(unittest.TestCase):
    def read(self, name):
        return (ROOT / "content/topics" / name).read_text(encoding="utf-8")

    def test_cli_symmetric_ca_contract_bilingual(self):
        shared = [
            "--ca", "caFile", "OPENSTOR_CLI_CA", "OPENSTOR_CLI_CA_<alias>",
            "--admin-ca", "adminCAFile", "OPENSTOR_CLI_ADMIN_CA",
            "OPENSTOR_CLI_ADMIN_CA_<alias>", "Root CAs", "Transport",
            "alias set", "Console",
        ]
        en = self.read("cli-sdk.md")
        zh = self.read("zh-cn-cli-sdk.md")
        for page, text in (("cli-sdk.md", en), ("zh-cn-cli-sdk.md", zh)):
            for needle in shared:
                with self.subTest(page=page, needle=needle):
                    self.assertIn(needle, text)
        for needle in (
            "command flag → alias environment variable → global environment variable → alias configuration → CLI global Root CAs",
            "replaces the CLI global `CAs/` pool only for its endpoint while still retaining OS system roots",
            "never implicitly inherit",
            "fails closed", "lower-priority", "CA fingerprint", "cache keys",
            "incompatible caller-supplied `Transport`", "stable absolute paths",
            "When `--api` is omitted", "signature auto-probing",
            "`--admin-ca` is validated locally as readable PEM without probing the Admin endpoint",
            "working directory",
            "CLI-only client", "adds no Console pages",
        ):
            with self.subTest(page="cli-sdk.md", needle=needle):
                self.assertIn(needle, en)
        for needle in (
            "命令行参数 → 别名环境变量 → 全局环境变量 → 别名配置 → CLI 全局 Root CAs",
            "只替换对应端点的 CLI 全局 `CAs/` 证书池，同时保留操作系统根证书",
            "绝不隐式继承", "故障关闭",
            "更低优先级", "CA 指纹", "缓存键", "不兼容", "稳定的绝对路径",
            "省略 `--api` 时", "签名自动探测",
            "`--admin-ca` 仅在本地校验为可读 PEM，不会探测 Admin 端点",
            "工作目录", "纯命令行客户端", "不添加 Console 页面",
        ):
            with self.subTest(page="zh-cn-cli-sdk.md", needle=needle):
                self.assertIn(needle, zh)

    def test_admin_tls_and_endpoint_pages_reference_symmetric_ca_guidance(self):
        pages = [
            "admin.md", "zh-cn-admin.md", "multi-user.md", "zh-cn-multi-user.md",
            "tls.md", "zh-cn-tls.md", "docker.md", "zh-cn-docker.md",
            "sts-web-identity.md", "zh-cn-sts-web-identity.md",
            "sts-keycloak.md", "zh-cn-sts-keycloak.md",
        ]
        for page in pages:
            text = self.read(page)
            for needle in ("--ca", "caFile", "--admin-ca", "adminCAFile", "#cli-endpoint-ca"):
                with self.subTest(page=page, needle=needle):
                    self.assertIn(needle, text)

    def test_admin_and_multi_user_require_management_listener_and_admin_url(self):
        for page in ("admin.md", "zh-cn-admin.md", "multi-user.md", "zh-cn-multi-user.md"):
            text = self.read(page)
            with self.subTest(page=page):
                self.assertIn("--admin-url http://localhost:9001", text)
                self.assertIn('openstor server --address "127.0.0.1:9000" --console-address "127.0.0.1:9001" /data', text)
                self.assertIn("--console-address", text)
                self.assertNotIn("single-port deployment", text)
                self.assertNotIn("single listener on port 9000", text)
                self.assertNotIn("为单端口部署", text)
                self.assertNotIn("监听在 9000 端口的单监听器", text)

    def test_server_release_docs_use_openstor_stable_promotion_lock(self):
        for page in (
            "releasing.md", "zh-cn-releasing.md",
            "release-promotion.md", "zh-cn-release-promotion.md",
        ):
            text = self.read(page)
            with self.subTest(page=page):
                self.assertIn("openstor-stable-promotion", text)
                self.assertNotIn("openstor-cli-stable-promotion", text)

    def test_console_docs_do_not_claim_event_hold_ui_or_typed_error_mapping(self):
        for page in (
            "dashboard.md", "zh-cn-dashboard.md",
            "limits.md", "zh-cn-openstor-limits.md",
            "cli-sdk.md", "zh-cn-cli-sdk.md",
            "s3-api-compatibility.md", "zh-cn-s3-api-compatibility.md",
        ):
            text = self.read(page)
            with self.subTest(page=page):
                self.assertNotIn("OpenStor event hold where the S3 protocol supports it", text)
                self.assertNotIn("在 S3 协议支持范围内的 OpenStor event hold", text)
                self.assertNotIn("maps Object Lock/event-hold", text)
                self.assertNotIn("return user-readable typed errors for event", text)
                self.assertNotIn("返回类型化的用户可读错误", text)

    def test_cli_ca_docs_do_not_add_console_functionality(self):
        for page in ("cli-sdk.md", "zh-cn-cli-sdk.md"):
            text = self.read(page)
            self.assertIn("Console", text)
            self.assertNotIn("openstor-cli admin console", text)


if __name__ == "__main__":
    unittest.main()
