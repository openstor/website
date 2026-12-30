"""Execute documented shell examples with a recording Docker stub, never a daemon."""
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
import unittest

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
            "1 GiB", "configured", "rename", "5 GiB",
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
    ASSETS = ROOT / "static/docs-assets/quickstart/dashboard"
    ASSET_URLS = [
        "/docs-assets/quickstart/dashboard/compose.full.yaml",
        "/docs-assets/quickstart/dashboard/env.example",
        "/docs-assets/quickstart/dashboard/scripts/certs-init.sh",
        "/docs-assets/quickstart/dashboard/scripts/iam-init.sh",
        "/docs-assets/quickstart/dashboard/scripts/dashboard-policy.json",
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
                needles = [
                    "compose.full.yaml", ".env.example", "docker compose",
                    "https://localhost:9443", "certs-init:/certs/ca.crt",
                    "--allow-writes",
                ]
                needles.append("只读" if page.startswith("zh") else "read-only")
                for needle in needles:
                    self.assertIn(needle, text)
                self.assertTrue("/topics/dashboard/" in text or "/topics/zh-cn-dashboard/" in text)
                for url in self.ASSET_URLS:
                    self.assertIn(url, text)

    def test_homepage_links_full_stack_quickstart_and_dashboard(self):
        en = (ROOT / "content/_index.md").read_text(encoding="utf-8")
        zh = (ROOT / "content/zh-cn/_index.md").read_text(encoding="utf-8")
        for text, lang in ((en, "en"), (zh, "zh")):
            with self.subTest(lang=lang):
                self.assertIn("/topics/quickstart/" if lang == "en" else "/topics/zh-cn-quickstart/", text)
                self.assertIn("/topics/dashboard/" if lang == "en" else "/topics/zh-cn-dashboard/", text)
                self.assertIn("compose.full.yaml", text)

    def test_dashboard_and_docker_pages_link_quickstart(self):
        en_quick = "/topics/quickstart/"
        zh_quick = "/topics/zh-cn-quickstart/"
        for page in ("dashboard.md", "docker.md", "docker-compose.md"):
            with self.subTest(page=page):
                self.assertIn(en_quick, self.read(page))
        for page in ("zh-cn-dashboard.md", "zh-cn-docker.md", "zh-cn-orchestration-docker-compose.md"):
            with self.subTest(page=page):
                self.assertIn(zh_quick, self.read(page))

    def test_dashboard_pages_document_trusted_reverse_proxy(self):
        for page in ("dashboard.md", "zh-cn-dashboard.md"):
            text = self.read(page)
            for needle in ("--trusted-proxy", "OPENSTOR_DASHBOARD_TRUSTED_PROXY",
                           "X-Forwarded-Proto", "X-Forwarded-Host", "--tls-cert", "--tls-key"):
                with self.subTest(page=page, needle=needle):
                    self.assertIn(needle, text)

    def test_downloadable_assets_reflect_verified_flags(self):
        compose = self.asset("compose.full.yaml")
        for needle in (
            "certs-init:", "openstor:", "iam-init:", "dashboard:",
            "ghcr.io/openstor/openstor:latest",
            "ghcr.io/openstor/openstor-cli:latest",
            "ghcr.io/openstor/dashboard:latest",
            "127.0.0.1:9443:9443", "127.0.0.1:9444:9444", "127.0.0.1:9445:9445",
            "--certs-dir", "/certs/server", "--address", "\":9444\"",
            "--admin-address", "\":9445\"", "--auth-mode", "native",
            "https://openstor:9444", "https://openstor:9445",
            "https://localhost:9443", "https://localhost:9444",
            "--s3-url", "--admin-url", "--s3-ca", "--admin-ca",
            "--public-url", "--tls-cert", "--tls-key", "--data-dir",
            "--allow-writes", "--allow-sharing", "--share-url",
        ):
            self.assertIn(needle, compose)
        env = self.asset("env.example")
        for needle in ("OPENSTOR_ROOT_USER=", "OPENSTOR_ROOT_PASSWORD=",
                       "DASHBOARD_IAM_USER=", "DASHBOARD_IAM_SECRET="):
            self.assertIn(needle, env)
        certs = self.asset("scripts/certs-init.sh")
        for needle in ("DNS:localhost", "IP:127.0.0.1", "DNS:openstor", "DNS:dashboard"):
            self.assertIn(needle, certs)
        iam = self.asset("scripts/iam-init.sh")
        for needle in ("openstor-cli", "admin info", "admin policy add", "admin user add", "admin policy set"):
            self.assertIn(needle, iam)
        policy = json.loads(self.asset("scripts/dashboard-policy.json"))
        actions = [action for statement in policy["Statement"] for action in statement["Action"]]
        self.assertIn("admin:*", actions)
        self.assertIn("s3:*", actions)


if __name__ == "__main__":
    unittest.main()
