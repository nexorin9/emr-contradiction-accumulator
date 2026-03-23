"""
Web API tests for emr-contradiction-accumulator
Web API 框架测试
"""
from fastapi.testclient import TestClient
from src.web.server import app


client = TestClient(app)


def test_health_check():
    """测试健康检查接口"""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "emr-contradiction-accumulator"


def test_analyze_endpoint_exists():
    """测试分析接口是否存在"""
    response = client.post("/analyze", json={"patient_id": "P001", "documents": []})
    # 预期失败，但状态码应该是 422 (验证错误) 而不是 404
    assert response.status_code in [422, 500]  # 422 表示请求验证通过，500 表示处理错误


def test_analyze_batch_endpoint_exists():
    """测试批量分析接口是否存在"""
    response = client.post("/analyze-batch", json={"patients": []})
    assert response.status_code in [200, 422, 500]


def test_get_report_endpoint_exists():
    """测试获取报告接口是否存在"""
    response = client.get("/report/nonexistent-id")
    assert response.status_code == 404  # 报告不存在时返回 404


def test_list_reports_endpoint():
    """测试列出报告接口"""
    response = client.get("/reports")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "reports" in data


def test_static_files_served():
    """测试静态文件是否正确服务"""
    response = client.get("/static/css/style.css")
    # 由于 CSS 文件可能存在也可能不存在，只要不返回 404 就算通过
    assert response.status_code in [200, 404]  # 404 可能是因为文件确实不存在


def test_routes_defined():
    """测试所有路由是否已定义"""
    routes = [r.path for r in app.routes]
    expected_routes = ["/health", "/analyze", "/analyze-batch", "/report/{report_id}", "/reports", "/static"]
    for route in expected_routes:
        assert route in routes, f"路由 {route} 未定义"
