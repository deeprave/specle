"""Contract checks for the trusted-publishing workflow."""

from pathlib import Path


def test_publish_workflow_requires_an_exact_verified_main_commit() -> None:
    workflow = (
        Path(__file__).parents[1] / ".github" / "workflows" / "publish.yml"
    ).read_text()

    assert "workflow_dispatch:" in workflow
    assert '"$GITHUB_REF" != "refs/heads/main"' in workflow
    assert "ref: ${{ github.sha }}" in workflow
    assert '"Test"' in workflow
    assert 'head_branch == "main"' in workflow
    assert "head_sha == env.DISPATCH_SHA" in workflow
    assert "tomllib" in workflow
    assert "v${version}" in workflow
    assert "gh release view" in workflow
    assert "git/ref/tags/$tag" in workflow


def test_publish_workflow_uses_oidc_before_creating_the_release() -> None:
    workflow = (
        Path(__file__).parents[1] / ".github" / "workflows" / "publish.yml"
    ).read_text()

    assert "id-token: write" in workflow
    assert "uv publish --trusted-publishing always" in workflow
    assert "environment:" not in workflow
    assert "needs: [validate, publish]" in workflow
    assert "gh release create" in workflow
    assert '--target "${{ needs.validate.outputs.sha }}"' in workflow
    assert "--generate-notes" in workflow
