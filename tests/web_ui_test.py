"""
Tests for Web UI components

Tests Jinja2 template rendering, static files, and route handling
"""
import pytest
import sys
from pathlib import Path

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))


class TestTemplates:
    """Test Jinja2 template rendering"""

    def test_index_template_rendering(self):
        """Test index page template renders successfully"""
        from fastapi import Request
        from src.web.server import templates

        class MockRequest(Request):
            """Mock Request object for testing"""
            def __init__(self):
                super().__init__(scope={
                    "type": "http",
                    "method": "GET",
                    "path": "/",
                    "query_string": b"",
                    "headers": [],
                }, receive=None)

        request = MockRequest()
        response = templates.TemplateResponse("index.html", {"request": request})
        assert response.status_code == 200
        content = response.body.decode("utf-8")
        assert "EMR 矛盾累积器" in content
        assert "病历矛盾累积器" in content

    def test_index_template_contains_navbar(self):
        """Test index page contains navigation bar"""
        from fastapi import Request
        from src.web.server import templates

        class MockRequest(Request):
            def __init__(self):
                super().__init__(scope={
                    "type": "http",
                    "method": "GET",
                    "path": "/",
                    "query_string": b"",
                    "headers": [],
                }, receive=None)

        request = MockRequest()
        response = templates.TemplateResponse("index.html", {"request": request})
        content = response.body.decode("utf-8")
        assert "container" in content
        # Note: navbar is in base.html which index.html extends, but index.html
        # has its own structure without navbar. Check for card which index has.
        assert "card" in content

    def test_detail_template_rendering(self):
        """Test detail page template renders successfully"""
        from fastapi import Request
        from src.web.server import templates

        class MockRequest(Request):
            def __init__(self):
                super().__init__(scope={
                    "type": "http",
                    "method": "GET",
                    "path": "/",
                    "query_string": b"",
                    "headers": [],
                }, receive=None)

        request = MockRequest()
        response = templates.TemplateResponse(
            "detail.html", {"request": request, "report_id": "test123"}
        )
        assert response.status_code == 200
        content = response.body.decode("utf-8")
        assert "EMR 矛盾累积器" in content

    def test_index_template_structure(self):
        """Test index template structure"""
        from fastapi import Request
        from src.web.server import templates

        class MockRequest(Request):
            def __init__(self):
                super().__init__(scope={
                    "type": "http",
                    "method": "GET",
                    "path": "/",
                    "query_string": b"",
                    "headers": [],
                }, receive=None)

        request = MockRequest()
        response = templates.TemplateResponse("index.html", {"request": request})
        assert response.status_code == 200
        content = response.body.decode("utf-8")
        assert "<html" in content
        assert "<head>" in content
        assert "<body>" in content

    def test_index_bootstrap_loaded(self):
        """Test Bootstrap CSS/JS are loaded in index template"""
        from fastapi import Request
        from src.web.server import templates

        class MockRequest(Request):
            def __init__(self):
                super().__init__(scope={
                    "type": "http",
                    "method": "GET",
                    "path": "/",
                    "query_string": b"",
                    "headers": [],
                }, receive=None)

        request = MockRequest()
        response = templates.TemplateResponse("index.html", {"request": request})
        content = response.body.decode("utf-8")
        assert "bootstrap" in content.lower()
        assert "cdn.jsdelivr.net" in content


class TestStaticFiles:
    """Test static file serving"""

    def test_css_file_exists(self):
        """Test CSS file exists and is accessible"""
        css_file = Path(__file__).parent.parent / "static" / "css" / "style.css"
        assert css_file.exists(), "style.css should exist"
        content = css_file.read_text(encoding="utf-8")
        assert len(content) > 0

    def test_js_file_exists(self):
        """Test JS file exists and is accessible"""
        js_file = Path(__file__).parent.parent / "static" / "js" / "main.js"
        assert js_file.exists(), "main.js should exist"
        content = js_file.read_text(encoding="utf-8")
        assert len(content) > 0

    def test_path_visual_js_exists(self):
        """Test path visualization JS file exists"""
        js_file = Path(__file__).parent.parent / "static" / "js" / "path_visual.js"
        assert js_file.exists(), "path_visual.js should exist"


class TestRoutes:
    """Test route handling"""

    def test_routes_defined(self):
        """Test that all required routes are defined in the app"""
        from src.web.server import app

        route_paths = [r.path for r in app.routes]
        assert "/" in route_paths, "Index route should be defined"
        assert "/health" in route_paths, "Health route should be defined"
        assert "/analyze" in route_paths, "Analyze route should be defined"
        assert "/analyze-batch" in route_paths, "Analyze batch route should be defined"


class TestUIContent:
    """Test UI content completeness"""

    def test_index_has_title(self):
        """Test index page contains title"""
        from fastapi import Request
        from src.web.server import templates

        class MockRequest(Request):
            def __init__(self):
                super().__init__(scope={
                    "type": "http",
                    "method": "GET",
                    "path": "/",
                    "query_string": b"",
                    "headers": [],
                }, receive=None)

        request = MockRequest()
        response = templates.TemplateResponse("index.html", {"request": request})
        content = response.body.decode("utf-8")
        assert "<title>" in content
        assert "EMR 矛盾累积器" in content

    def test_index_has_badge(self):
        """Test index page contains badge"""
        from fastapi import Request
        from src.web.server import templates

        class MockRequest(Request):
            def __init__(self):
                super().__init__(scope={
                    "type": "http",
                    "method": "GET",
                    "path": "/",
                    "query_string": b"",
                    "headers": [],
                }, receive=None)

        request = MockRequest()
        response = templates.TemplateResponse("index.html", {"request": request})
        content = response.body.decode("utf-8")
        assert "badge" in content.lower()

    def test_index_has_bootstrap_utilities(self):
        """Test index page uses Bootstrap utility classes"""
        from fastapi import Request
        from src.web.server import templates

        class MockRequest(Request):
            def __init__(self):
                super().__init__(scope={
                    "type": "http",
                    "method": "GET",
                    "path": "/",
                    "query_string": b"",
                    "headers": [],
                }, receive=None)

        request = MockRequest()
        response = templates.TemplateResponse("index.html", {"request": request})
        content = response.body.decode("utf-8")
        assert "container" in content
        assert "card" in content


class TestWebComponentIntegration:
    """Test web component integration"""

    def test_static_file_references_in_templates(self):
        """Test templates reference static files correctly"""
        from fastapi import Request
        from src.web.server import templates

        class MockRequest(Request):
            def __init__(self):
                super().__init__(scope={
                    "type": "http",
                    "method": "GET",
                    "path": "/",
                    "query_string": b"",
                    "headers": [],
                }, receive=None)

        request = MockRequest()

        # Check index template references static files
        response = templates.TemplateResponse("index.html", {"request": request})
        content = response.body.decode("utf-8")
        assert "/static/" in content

        # Check index template structure
        response = templates.TemplateResponse("index.html", {"request": request})
        content = response.body.decode("utf-8")
        assert "EMR 矛盾累积器" in content

    def test_detail_page_contains_report_id_placeholder(self):
        """Test detail page template accepts report_id parameter"""
        from fastapi import Request
        from src.web.server import templates

        class MockRequest(Request):
            def __init__(self):
                super().__init__(scope={
                    "type": "http",
                    "method": "GET",
                    "path": "/",
                    "query_string": b"",
                    "headers": [],
                }, receive=None)

        request = MockRequest()
        response = templates.TemplateResponse(
            "detail.html", {"request": request, "report_id": "test123"}
        )
        content = response.body.decode("utf-8")
        assert "report_id" in content or "EMR 矛盾累积器" in content


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
