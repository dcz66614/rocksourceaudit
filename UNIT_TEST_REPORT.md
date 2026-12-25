# Unit test + verify report (R2)

34 tests, unittest discover:
test_archive_b (test_core.Classify.test_archive_b) ... ok
test_archive_md5 (test_core.Classify.test_archive_md5) ... ok
test_branch (test_core.Classify.test_branch) ... ok
test_codeload_moving_no_refs_heads (test_core.Classify.test_codeload_moving_no_refs_heads) ... ok
test_default_tag_not_moving_frozen_set (test_core.Classify.test_default_tag_not_moving_frozen_set) ... ok
test_empty_md5_is_b (test_core.Classify.test_empty_md5_is_b) ... ok
test_git_at_scp_like (test_core.Classify.test_git_at_scp_like) ... ok
test_git_plus_http_md5_still_a (test_core.Classify.test_git_plus_http_md5_still_a) ... ok
test_github_git_rewrite (test_core.Classify.test_github_git_rewrite) ... ok
test_http_no_md5 (test_core.Classify.test_http_no_md5) ... ok
test_http_with_md5_clean (test_core.Classify.test_http_with_md5_clean) ... ok
test_moving_archive_refs_heads (test_core.Classify.test_moving_archive_refs_heads) ... ok
test_moving_tag (test_core.Classify.test_moving_tag) ... ok
test_nongithub_git (test_core.Classify.test_nongithub_git) ... ok
test_placeholder_url_parse_error (test_core.Classify.test_placeholder_url_parse_error) ... ok
test_svn_hg_cvs_bzr_schemes (test_core.Classify.test_svn_hg_cvs_bzr_schemes) ... ok
test_tagged_clean (test_core.Classify.test_tagged_clean) ... ok
test_unpinned (test_core.Classify.test_unpinned) ... ok
test_host_owner (test_core.Cluster.test_host_owner) ... ok
test_maintainer_first (test_core.Cluster.test_maintainer_first) ... ok
test_block_comment_and_commented_tag (test_core.Parse.test_block_comment_and_commented_tag) ... ok
test_comma_and_dots_inside_string (test_core.Parse.test_comma_and_dots_inside_string) ... ok
test_comment_markers_inside_string (test_core.Parse.test_comment_markers_inside_string) ... ok
test_concat_var (test_core.Parse.test_concat_var) ... ok
test_gsub_prefix (test_core.Parse.test_gsub_prefix) ... ok
test_if_else_source_tag (test_core.Parse.test_if_else_source_tag) ... ok
test_local_table_fields (test_core.Parse.test_local_table_fields) ... ok
test_long_bracket (test_core.Parse.test_long_bracket) ... ok
test_parse_error_empty (test_core.Parse.test_parse_error_empty) ... ok
test_ternary_local (test_core.Parse.test_ternary_local) ... ok
test_unknown_identifier_fail_closed (test_core.Parse.test_unknown_identifier_fail_closed) ... ok
test_version_global_and_match (test_core.Parse.test_version_global_and_match) ... ok
test_prerelease_boundaries (test_core.Version.test_prerelease_boundaries) ... ok
test_vkey_ordering (test_core.Version.test_vkey_ordering) ... ok

----------------------------------------------------------------------
Ran 34 tests in 0.013s

OK

verify_all:
ALL PASS frame=1408 eligible=1398 track_a=371 headline=26.54% pilot=24.7% audit=80/80

CLI live: mkdir exit 0, luatd exit 1, inspect exit 0 (Track B), log4l exit 1 rockspec_only=false.
