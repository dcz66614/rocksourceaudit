import sys, unittest
sys.path.insert(0, "src")
sys.path.insert(0, "scripts")
from rock_source_audit.core import audit_text, vkey, is_prerelease
from analyze import cluster


def spec(src, pre=""):
    return f'{pre}package="x"\nversion="1.0-1"\nsource={{{src}}}\n'


class Classify(unittest.TestCase):
    def test_branch(self):
        self.assertTrue(audit_text(spec('url="git+https://github.com/a/b.git",branch="main"'))["track_a"])

    def test_tagged_clean(self):
        self.assertEqual(audit_text(spec('url="git+https://github.com/a/b.git",tag="v1"'))["leaf"], "clean")

    def test_github_git_rewrite(self):
        self.assertEqual(audit_text(spec('url="git://github.com/a/b",tag="v1"'))["leaf"], "clean")

    def test_nongithub_git(self):
        self.assertTrue(audit_text(spec('url="git://example.com/b",tag="v1"'))["track_a"])

    def test_unpinned(self):
        self.assertTrue(audit_text(spec('url="git+https://github.com/a/b.git"'))["track_a"])

    def test_moving_tag(self):
        self.assertTrue(audit_text(spec('url="git+https://github.com/a/b.git",tag="master"'))["track_a"])

    def test_default_tag_not_moving_frozen_set(self):
        # R1: MOVING is the frozen set; default/latest are not in it.
        self.assertEqual(audit_text(spec('url="hg+https://example.com/b",tag="default"'))["leaf"], "clean")

    def test_archive_b(self):
        self.assertEqual(audit_text(spec('url="https://example.com/b-1.zip"'))["leaf"], "track_b")

    def test_archive_md5(self):
        self.assertEqual(audit_text(spec('url="https://example.com/b-1.zip",md5="abc"'))["leaf"], "clean")

    def test_empty_md5_is_b(self):
        self.assertEqual(audit_text(spec('url="https://example.com/b-1.zip",md5=""'))["leaf"], "track_b")

    def test_http_no_md5(self):
        self.assertTrue(audit_text(spec('url="http://example.com/b.zip"'))["track_a"])

    def test_http_with_md5_clean(self):
        self.assertEqual(audit_text(spec('url="http://example.com/b.zip",md5="abc"'))["leaf"], "clean")

    def test_git_plus_http_md5_still_a(self):
        # R1: md5 does not exempt VCS-over-http plaintext.
        r = audit_text(spec('url="git+http://example.com/b.git",tag="v1",md5="abc"'))
        self.assertIn("A3_vcs_plaintext_http", r["reasons"])

    def test_svn_hg_cvs_bzr_schemes(self):
        for scheme in ("svn", "hg", "cvs", "bzr"):
            r = audit_text(spec(f'url="{scheme}://example.com/b"'))
            self.assertTrue(r["track_a"], scheme)
            r = audit_text(spec(f'url="{scheme}://example.com/b",tag="v1"'))
            self.assertEqual(r["leaf"], "clean", scheme)

    def test_git_at_scp_like(self):
        self.assertTrue(audit_text(spec('url="git@github.com:a/b"'))["track_a"])
        self.assertEqual(audit_text(spec('url="git@github.com:a/b",tag="v1"'))["leaf"], "clean")

    def test_moving_archive_refs_heads(self):
        self.assertTrue(audit_text(spec('url="https://github.com/a/b/archive/refs/heads/main.zip"'))["track_a"])

    def test_codeload_moving_no_refs_heads(self):
        self.assertTrue(audit_text(spec('url="https://codeload.github.com/a/b/zip/main"'))["track_a"])
        self.assertTrue(audit_text(spec('url="https://codeload.github.com/a/b/tar.gz/refs/heads/dev"'))["track_a"])
        self.assertEqual(audit_text(spec('url="https://codeload.github.com/a/b/zip/v1.0",md5="x"'))["leaf"], "clean")

    def test_placeholder_url_parse_error(self):
        for u in ("...", ".", "", "/home/user/x"):
            self.assertEqual(audit_text(spec(f'url="{u}"'))["leaf"], "parse_error", u)


class Parse(unittest.TestCase):
    def test_concat_var(self):
        t = 'local v="1.0"\npackage="x"\nversion="1.0-1"\nsource={url="https://github.com/a/b/archive/v"..v..".zip"}'
        self.assertEqual(audit_text(t)["leaf"], "track_b")

    def test_long_bracket(self):
        self.assertEqual(audit_text(spec('url=[[git://github.com/a/b]],tag=[[v1]]'))["leaf"], "clean")

    def test_parse_error_empty(self):
        self.assertEqual(audit_text(spec(''))["leaf"], "parse_error")

    def test_unknown_identifier_fail_closed(self):
        # R1: unknown identifiers must not be substituted with version.
        r = audit_text(spec('url="https://example.com/"..mystery..".zip"'))
        self.assertEqual(r["leaf"], "parse_error")
        self.assertEqual(r["unresolved_fields"], ["url"])
        r = audit_text(spec('url="git+https://github.com/a/b.git",tag=mystery'))
        self.assertEqual(r["leaf"], "parse_error")

    def test_comma_and_dots_inside_string(self):
        r = audit_text(spec('url="https://example.com/a,b..c-1.zip",md5="abc"'))
        self.assertEqual(r["url"], "https://example.com/a,b..c-1.zip")
        self.assertEqual(r["leaf"], "clean")

    def test_comment_markers_inside_string(self):
        r = audit_text(spec('url="https://example.com/a--b-1.zip",md5="abc" -- trailing\n'))
        self.assertEqual(r["url"], "https://example.com/a--b-1.zip")

    def test_block_comment_and_commented_tag(self):
        t = spec('url="git+https://github.com/a/b.git", --[[\ntag="v1"]]\n')
        self.assertTrue(audit_text(t)["track_a"])  # tag commented out: unpinned

    def test_ternary_local(self):
        pre = 'local package_version="0.1.0"\nlocal git_checkout = package_version == "dev" and "master" or package_version\n'
        r = audit_text(spec('url="git+https://github.com/a/b.git",branch=git_checkout', pre))
        self.assertEqual(r["branch"], "0.1.0")

    def test_if_else_source_tag(self):
        t = ('local package_version="0.3.4"\npackage="x"\nversion="0.3.4-0"\n'
             'source={url="git+https://github.com/a/b.git"}\n'
             'if package_version == "scm" then source.branch = "master" '
             'else source.tag = "v" .. package_version end\n')
        r = audit_text(t)
        self.assertEqual((r["tag"], r["leaf"]), ("v0.3.4", "clean"))

    def test_local_table_fields(self):
        pre = 'local git = {\n user = "a", repo = "b",\n tag = "v1.0"\n}\n'
        r = audit_text(spec('url="git+https://github.com/"..git.user.."/"..git.repo..".git",tag=git.tag', pre))
        self.assertEqual(r["leaf"], "clean")

    def test_version_global_and_match(self):
        r = audit_text(spec("url='git+https://github.com/a/b.git',tag='v'..version:match('^(.-)-')"))
        self.assertEqual(r["tag"], "v1.0")

    def test_gsub_prefix(self):
        pre = "local repo_url='https://github.com/a/b'\n"
        r = audit_text(spec("url=repo_url:gsub('^','git+')", pre))
        self.assertEqual(r["url"], "git+https://github.com/a/b")


class Version(unittest.TestCase):
    def test_vkey_ordering(self):
        self.assertLess(vkey("v0.1-1"), vkey("2.0-1"))
        self.assertLess(vkey("1.2-1"), vkey("1.10-1"))
        self.assertLess(vkey("1.0-1"), vkey("1.0.1-1"))
        self.assertEqual(vkey("1.0-1"), vkey("1.0.0-1"))
        self.assertLess(vkey("0.0.1"), vkey("0.0.1-1"))

    def test_prerelease_boundaries(self):
        for v in ("scm-1", "dev-0", "1.0beta-1", "0.1.0rc4-1", "0.1.0.rc2-1", "main-1"):
            self.assertTrue(is_prerelease(v), v)
        for v in ("1.0-1", "0.1.0-1", "2.0-1", "1.0-source-1"):
            self.assertFalse(is_prerelease(v), v)


class Cluster(unittest.TestCase):
    def test_host_owner(self):
        a = {"module": "m1", "maintainer": None, "homepage": "https://github.com/Alice/repo1"}
        b = {"module": "m2", "maintainer": None, "homepage": "https://github.com/alice/repo2"}
        self.assertEqual(cluster(a), cluster(b))
        self.assertEqual(cluster(a), "homepage:github.com/alice")

    def test_maintainer_first(self):
        x = {"module": "m", "maintainer": "Bob", "homepage": "https://github.com/alice/r"}
        self.assertEqual(cluster(x), "maintainer:bob")


if __name__ == "__main__":
    unittest.main()
