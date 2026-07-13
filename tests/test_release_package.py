from pathlib import Path
import json
import re
import struct
import unittest
import zipfile


ROOT = Path(__file__).resolve().parents[1]
SKILL_ROOT = ROOT / "red_skills/songrong-parent-child-communication"
NEW_TEMPLATE = SKILL_ROOT / "assets/songrong-visual-system.html"
OLD_TEMPLATE = SKILL_ROOT / "assets/guizang-swiss.html"
PREVIEW = ROOT / "preview"
RELEASE = ROOT / "release"
XHS_POSTS = ROOT / "xhs-posts"
VERSION = "v1.0.0-beta"


def png_dimensions(path: Path) -> tuple[int, int]:
    data = path.read_bytes()[:24]
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise AssertionError(f"Not a PNG: {path}")
    return struct.unpack(">II", data[16:24])


class ReleasePackageTests(unittest.TestCase):
    def test_required_release_files_exist(self):
        required = [
            "README.md",
            "upload_prompt.md",
            "skill_config.json",
            "red_skills/songrong-parent-child-communication/SKILL.md",
            "red_skills/songrong-parent-child-communication/agents/openai.yaml",
            "red_skills/songrong-parent-child-communication/references/strategy_catalog.json",
            "red_skills/songrong-parent-child-communication/assets/songrong-visual-system.html",
            "red_skills/songrong-parent-child-communication/scripts/generate_artifacts.mjs",
            "red_skills/songrong-parent-child-communication/references/artifact-generation.md",
            "examples/artifact-input-9-learning.json",
            "sales/product-description.md",
            "sales/pricing.md",
        ]
        missing = [path for path in required if not (ROOT / path).is_file()]
        self.assertEqual([], missing)

    def test_upload_prompt_contains_product_contract(self):
        prompt = (ROOT / "upload_prompt.md").read_text(encoding="utf-8")
        required_phrases = [
            "屏幕",
            "学习",
            "作息",
            "就餐",
            "外出",
            "做客",
            "家务责任",
            "冲突修复",
            "4-6",
            "7-9",
            "10-12",
            "事前",
            "当下",
            "事后",
            "最多追问 3 个",
            "是否确认更新",
            "可直接截图",
            "不虚构下载链接",
            "优先保障安全",
            "不保证孩子自律",
        ]
        for phrase in required_phrases:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, prompt)

    def test_config_declares_supported_scope(self):
        config = json.loads((ROOT / "skill_config.json").read_text(encoding="utf-8"))
        self.assertEqual("4-12", config["age_range"])
        self.assertEqual(
            {"mobile_cards", "schedule_xlsx", "a4_annexes", "family_profile"},
            set(config["outputs"]),
        )

    def test_songrong_template_replaces_removed_template(self):
        self.assertTrue(NEW_TEMPLATE.is_file())
        self.assertFalse(OLD_TEMPLATE.exists())

    def test_songrong_visual_template_contract(self):
        self.assertTrue(NEW_TEMPLATE.is_file())
        template = NEW_TEMPLATE.read_text(encoding="utf-8")
        for token in (
            "1080px",
            "1440px",
            "210mm",
            "size: A4",
            "#153D2E",
            "#F05A3F",
            "#F4C542",
            "#DCEBE5",
            "songrong-cover",
            "songrong-roots",
            "songrong-dialogue",
            "grid-template-rows: auto 1fr 1fr auto;",
        ):
            with self.subTest(token=token):
                self.assertIn(token, template)

    def test_production_files_exclude_removed_visual_branding(self):
        banned = [
            "gui" + "zang",
            "Gui" + "zang",
            "GUI" + "ZHANG",
            "归" + "藏",
            "Swiss",
            "瑞" + "士",
            "Safety " + "Orange",
        ]
        paths = [
            SKILL_ROOT / "SKILL.md",
            SKILL_ROOT / "scripts/generate_artifacts.mjs",
            SKILL_ROOT / "scripts/generate_solution.py",
            SKILL_ROOT / "references/visual-system.md",
            ROOT / "upload_prompt.md",
            ROOT / "skill_config.json",
        ]
        for path in paths:
            content = path.read_text(encoding="utf-8")
            for phrase in banned:
                with self.subTest(file=str(path), phrase=phrase):
                    self.assertNotIn(phrase, content)

    def test_examples_cover_three_age_stages_and_scenarios(self):
        expected = {
            "examples/outing-4-6.md": ("4-6 岁", "外出"),
            "examples/screen-7-9.md": ("7-9 岁", "屏幕"),
            "examples/visiting-10-12.md": ("10-12 岁", "做客"),
        }
        for relative, phrases in expected.items():
            with self.subTest(file=relative):
                content = (ROOT / relative).read_text(encoding="utf-8")
                for phrase in phrases:
                    self.assertIn(phrase, content)
                self.assertIn("事前 SOP", content)
                self.assertIn("是否确认更新", content)

    def test_pricing_contains_release_ladder(self):
        pricing = (ROOT / "sales/pricing.md").read_text(encoding="utf-8")
        for phrase in ("内测", "免费", "¥19.9", "¥29.9", "¥39.9-59.9"):
            self.assertIn(phrase, pricing)

    def test_readme_covers_publish_and_use_workflow(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for heading in (
            "## 上传发布",
            "## 第一次使用",
            "## 下次继续",
            "## 平台能力降级",
            "## 运行测试",
            "## 发布前检查",
        ):
            self.assertIn(heading, readme)

    def test_file_capable_runtime_requires_real_attachments(self):
        skill = (
            ROOT / "red_skills/songrong-parent-child-communication/SKILL.md"
        ).read_text(encoding="utf-8")
        prompt = (ROOT / "upload_prompt.md").read_text(encoding="utf-8")
        schema = (
            ROOT
            / "red_skills/songrong-parent-child-communication/references/output-schema.md"
        ).read_text(encoding="utf-8")
        for content in (skill, prompt, schema):
            self.assertIn("7 张", content)
            self.assertIn("可编辑", content)
            self.assertIn("A4", content)
            self.assertIn("检查文件", content)

    def test_skill_routes_file_capable_runs_through_manifest(self):
        skill = (
            ROOT / "red_skills/songrong-parent-child-communication/SKILL.md"
        ).read_text(encoding="utf-8")
        protocol = (
            ROOT
            / "red_skills/songrong-parent-child-communication/references/artifact-generation.md"
        ).read_text(encoding="utf-8")
        for phrase in ("generate_artifacts.mjs", "manifest.json", "profile_status"):
            self.assertIn(phrase, skill)
        for phrase in ("1080×1440", "pdf_pages", "layout_issues", "missing_text"):
            self.assertIn(phrase, protocol)

    def test_preview_uses_generated_songrong_artifacts(self):
        index = (PREVIEW / "index.html").read_text(encoding="utf-8")
        for filename in (
            "output/card-01.png",
            "output/card-07.png",
            "output/songrong-annexes-a4.pdf",
            "output/songrong-schedule.xlsx",
        ):
            self.assertIn(filename, index)
        manifest = json.loads(
            (PREVIEW / "output/manifest.json").read_text(encoding="utf-8")
        )
        self.assertEqual("passed", manifest["status"])
        self.assertEqual("songrong-symbiosis-path", manifest["visual_system"])

    def test_public_beta_metadata_is_consistent(self):
        config = json.loads((ROOT / "skill_config.json").read_text(encoding="utf-8"))
        self.assertEqual(VERSION, config["version"])
        self.assertEqual("public_beta_30", config["release_stage"])
        for path in (ROOT / "README.md", ROOT / "RELEASE_NOTES.md", ROOT / "ACCEPTANCE.md"):
            self.assertIn(VERSION, path.read_text(encoding="utf-8"), path.name)

    def test_xiaohongshu_launch_packages_are_complete(self):
        required_files = {
            "post.md",
            "caption-short.txt",
            "caption-long.txt",
            "tags.txt",
            "pinned-comment.txt",
            "reply-templates.md",
            "publish-checklist.md",
            "result.md",
        }
        expected = {
            "087-songrong-skill-launch": 7,
            "088-age5-dinner-skill-demo": 7,
            "089-songrong-skill-beta-30": 5,
        }
        for slug, image_count in expected.items():
            with self.subTest(post=slug):
                folder = XHS_POSTS / slug
                self.assertTrue(folder.is_dir())
                self.assertEqual([], [name for name in required_files if not (folder / name).is_file()])
                images = sorted((folder / "images").glob("*.png"))
                self.assertEqual(image_count, len(images))
                self.assertTrue(all(png_dimensions(path) == (1080, 1440) for path in images))
                tags = (folder / "tags.txt").read_text(encoding="utf-8")
                for tag in ("#读书", "#读书分享", "#松茸焕新屋"):
                    self.assertIn(tag, tags)

    def test_public_text_does_not_leak_local_paths_or_credentials(self):
        banned_patterns = (
            re.compile(r"/Users/[A-Za-z0-9._-]+"),
            re.compile(r"localhost:\d+"),
            re.compile(r"ghp_[A-Za-z0-9]{20,}"),
            re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
            re.compile(r"BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY"),
        )
        text_suffixes = {".md", ".txt", ".json", ".yaml", ".yml", ".py", ".mjs", ".html"}
        violations = []
        for path in ROOT.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in text_suffixes:
                continue
            content = path.read_text(encoding="utf-8")
            for pattern in banned_patterns:
                if pattern.search(content):
                    violations.append(f"{path.relative_to(ROOT)}: {pattern.pattern}")
        self.assertEqual([], violations)

    def test_beta_archives_contain_expected_scope(self):
        skill_archive = RELEASE / f"songrong-parent-child-communication-skill-{VERSION}.zip"
        full_archive = RELEASE / f"松茸亲子沟通工具箱-{VERSION}-完整发布包.zip"
        checksums = RELEASE / "SHA256SUMS.txt"
        self.assertTrue(skill_archive.is_file())
        self.assertTrue(full_archive.is_file())
        self.assertTrue(checksums.is_file())
        self.assertEqual(2, len(list(RELEASE.glob("*.zip"))))
        with zipfile.ZipFile(skill_archive) as archive:
            names = set(archive.namelist())
        self.assertIn(
            "songrong-parent-child-communication/assets/songrong-visual-system.html",
            names,
        )
        self.assertIn("songrong-parent-child-communication/SKILL.md", names)
        self.assertFalse(any(name.startswith(("tests/", "sales/", "xhs-posts/", "test-runs/")) for name in names))
        self.assertFalse(any("guizang-swiss.html" in name for name in names))

        with zipfile.ZipFile(full_archive) as archive:
            names = set(archive.namelist())
        for prefix in ("tests/", "sales/", "xhs-posts/", "test-runs/"):
            self.assertTrue(any(name.startswith(prefix) for name in names), prefix)


if __name__ == "__main__":
    unittest.main()
