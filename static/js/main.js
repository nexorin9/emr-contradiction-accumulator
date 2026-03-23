// Main JavaScript for emr-contradiction-accumulator
// Web UI 交互逻辑

document.addEventListener('DOMContentLoaded', function() {
    console.log('EMR Contradiction Accumulator UI loaded');

    // 初始化
    initUI();

    // 初始化模态框
    initModals();

    // 初始化事件监听
    initEventListeners();
});

// 初始化 UI
function initUI() {
    // 加载患者数据（如果存在 report_id）
    const reportId = getParameterByName('report_id');
    if (reportId) {
        loadReport(reportId);
    }
}

// 获取 URL 参数
function getParameterByName(name, url) {
    if (!url) url = window.location.href;
    name = name.replace(/[\[\]]/g, '\\$&');
    var regex = new RegExp('[?&]' + name + '(=([^&#]*)|&|#|$)'),
        results = regex.exec(url);
    if (!results) return null;
    if (!results[2]) return '';
    return decodeURIComponent(results[2].replace(/\+/g, ' '));
}

// 加载报告
function loadReport(reportId) {
    // TODO: 实现报告加载
    console.log('Loading report:', reportId);

    // 模拟数据
    setTimeout(function() {
        // 设置患者信息
        document.getElementById('patient-id').textContent = 'P001';
        document.getElementById('doc-count').textContent = '5';
        document.getElementById('contra-count').textContent = '2';

        // 设置风险评分
        document.getElementById('risk-score').textContent = '5.5';
        document.getElementById('risk-level').textContent = '风险等级: 中';
        document.getElementById('risk-level').className = 'text-warning fw-bold';

        // 更新进度圈
        updateProgressCircle('risk-score', 55);

        // 加载矛盾列表
        loadContradictions();
    }, 500);
}

// 更新进度圈
function updateProgressCircle(elementId, percentage) {
    const element = document.getElementById(elementId);
    if (element) {
        const color = getRiskColor(percentage);
        element.parentElement.style.setProperty('--gradient-color', color);
    }
}

// 获取风险颜色
function getRiskColor(score) {
    if (score < 30) return '#198754'; // 绿色 - 低
    if (score < 50) return '#ffc107'; // 黄色 - 中
    if (score < 70) return '#fd7e14'; // 橙色 - 高
    return '#dc3545'; // 红色 - 极高
}

// 加载矛盾列表
function loadContradictions() {
    // TODO: 实现矛盾列表加载
    console.log('Loading contradictions');

    // 模拟数据
    const dataList = document.getElementById('contradictions-list');
    if (dataList) {
        dataList.innerHTML = `
            <div class="list-group">
                <div class="list-group-item list-group-item-warning">
                    <div class="d-flex w-100 justify-content-between">
                        <h5 class="mb-1">时间矛盾</h5>
                        <span class="badge bg-warning text-dark">严重度: 3/5</span>
                    </div>
                    <p class="mb-1">主诉发热3天但体温单显示第1天体温正常</p>
                    <small>传播路径: doc1 -> doc2</small>
                </div>
                <div class="list-group-item list-group-item-danger">
                    <div class="d-flex w-100 justify-content-between">
                        <h5 class="mb-1">数值矛盾</h5>
                        <span class="badge bg-danger">严重度: 4/5</span>
                    </div>
                    <p class="mb-1">血压180/110但医嘱未调整降压药</p>
                    <small>传播路径: doc1 -> 医嘱</small>
                </div>
            </div>
        `;
    }

    // 初始化路径可视化
    initPathVisualization();
}

// 初始化路径可视化
function initPathVisualization() {
    const canvas = document.getElementById('path-graph');
    if (canvas) {
        console.log('Initializing path graph visualization');

        // 加载示例数据
        const ctx = canvas.getContext('2d');
        if (ctx) {
            const container = canvas.parentElement;
            canvas.width = container.clientWidth;
            canvas.height = 300;

            // 使用 path_visual.js 中的初始化函数
            if (typeof PathVisual !== 'undefined' && PathVisual.initPathVisualization) {
                PathVisual.initPathVisualization(PathVisual.exampleData);
            } else {
                // 简单的示例绘制
                ctx.clearRect(0, 0, canvas.width, canvas.height);
                drawNode(ctx, 100, 150, 'doc1', '#6c757d');
                drawNode(ctx, 300, 100, 'doc2', '#6c757d');
                drawNode(ctx, 300, 200, 'contradiction', '#dc3545');
                drawEdge(ctx, 100, 150, 300, 100);
                drawEdge(ctx, 100, 150, 300, 200);
            }
        }
    }
}

// 绘制节点
function drawNode(ctx, x, y, label, color) {
    ctx.beginPath();
    ctx.arc(x, y, 30, 0, 2 * Math.PI);
    ctx.fillStyle = color;
    ctx.fill();
    ctx.strokeStyle = '#fff';
    ctx.lineWidth = 2;
    ctx.stroke();

    ctx.fillStyle = '#fff';
    ctx.font = '12px Arial';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(label, x, y);
}

// 绘制边
function drawEdge(ctx, x1, y1, x2, y2) {
    ctx.beginPath();
    ctx.moveTo(x1 + 30, y1);
    ctx.lineTo(x2 - 30, y2);
    ctx.strokeStyle = '#adb5bd';
    ctx.lineWidth = 2;
    ctx.stroke();

    // 箭头
    const angle = Math.atan2(y2 - y1, x2 - x1);
    const arrowSize = 5;
    ctx.beginPath();
    ctx.moveTo(x2 - 30, y2);
    ctx.lineTo(
        x2 - 30 - arrowSize * Math.cos(angle - Math.PI / 6),
        y2 - arrowSize * Math.sin(angle - Math.PI / 6)
    );
    ctx.lineTo(
        x2 - 30 - arrowSize * Math.cos(angle + Math.PI / 6),
        y2 + arrowSize * Math.sin(angle + Math.PI / 6)
    );
    ctx.closePath();
    ctx.fillStyle = '#adb5bd';
    ctx.fill();
}

// API 调用
async function apiCall(endpoint, method = 'GET', body = null) {
    try {
        const response = await fetch(endpoint, {
            method: method,
            headers: {
                'Content-Type': 'application/json'
            },
            body: body ? JSON.stringify(body) : null
        });

        if (!response.ok) {
            throw new Error(`API error: ${response.status}`);
        }

        return await response.json();
    } catch (error) {
        console.error('API call error:', error);
        alert('API 调用失败: ' + error.message);
        return null;
    }
}

// 暴露全局函数
window.emrApp = {
    getParameterByName: getParameterByName,
    loadReport: loadReport,
    updateProgressCircle: updateProgressCircle,
    apiCall: apiCall
};

// ==================== 模态框初始化 ====================
function initModals() {
    // 获取所有带 data-bs-toggle="modal" 的元素
    document.querySelectorAll('[data-bs-toggle="modal"]').forEach(element => {
        element.addEventListener('click', function() {
            const target = this.getAttribute('data-bs-target');
            const modalElement = document.querySelector(target);
            if (modalElement) {
                new bootstrap.Modal(modalElement).show();
            }
        });
    });
}

// ==================== 事件监听器 ====================
function initEventListeners() {
    // 表单提交
    document.querySelectorAll('form').forEach(form => {
        form.addEventListener('submit', function(e) {
            // 验证表单
            if (!form.checkValidity()) {
                e.preventDefault();
                form.classList.add('was-validated');
            }
        });
    });

    // 文件上传预览
    const fileInputs = document.querySelectorAll('input[type="file"]');
    fileInputs.forEach(input => {
        input.addEventListener('change', function() {
            if (this.files && this.files[0]) {
                const fileName = this.files[0].name;
                const reviewText = this.parentElement.querySelector('.review-text');
                if (reviewText) {
                    reviewText.textContent = fileName;
                }
            }
        });
    });

    // 搜索框
    const searchInput = document.querySelector('.search-input');
    if (searchInput) {
        searchInput.addEventListener('input', function(e) {
            const query = e.target.value.toLowerCase();
            emrApp.filterResults(query);
        });
    }
}

// ==================== 路径可视化扩展 ====================
window.initPathVisualization = function() {
    const canvas = document.getElementById('path-graph');
    if (canvas) {
        console.log('Initializing path graph visualization');

        // 简单的示例绘制
        const ctx = canvas.getContext('2d');
        const container = canvas.parentElement;

        // 设置画布大小
        canvas.width = container.clientWidth;
        canvas.height = 300;

        if (ctx) {
            ctx.clearRect(0, 0, canvas.width, canvas.height);

            // 绘制示例节点
            drawNode(ctx, 100, 150, 'doc1', '#6c757d', 'event');
            drawNode(ctx, 300, 100, 'doc2', '#6c757d', 'event');
            drawNode(ctx, 300, 200, 'contradiction', '#dc3545', 'contradiction');

            // 绘制边
            drawEdge(ctx, 100, 150, 300, 100, 'event');
            drawEdge(ctx, 100, 150, 300, 200, 'contradiction');

            // 添加交互
            addNodeInteraction(ctx, canvas);
        }
    }
};

// 增强的节点绘制函数
window.drawNode = function(ctx, x, y, label, color, type) {
    ctx.beginPath();
    ctx.arc(x, y, 30, 0, 2 * Math.PI);
    ctx.fillStyle = color;
    ctx.fill();
    ctx.strokeStyle = '#fff';
    ctx.lineWidth = 2;
    ctx.stroke();

    // 根据类型绘制不同图标
    let icon = '';
    switch(type) {
        case 'contradiction': icon = '\u26A0'; break; // 警告符号
        case 'temporal': icon = '\u23F1'; break; // 沙漏
        case 'numerical': icon = '\u2116'; break; // 数字符号
        default: icon = '\uF0F6'; // 文档符号
    }

    ctx.fillStyle = '#fff';
    ctx.font = '12px Arial';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(label, x, y);
};

// 增强的边绘制函数
window.drawEdge = function(ctx, x1, y1, x2, y2, type) {
    ctx.beginPath();
    ctx.moveTo(x1 + 30, y1);
    ctx.lineTo(x2 - 30, y2);
    ctx.strokeStyle = type === 'contradiction' ? '#dc3545' : '#adb5bd';
    ctx.lineWidth = type === 'contradiction' ? 2 : 1;
    ctx.stroke();

    // 箭头
    const angle = Math.atan2(y2 - y1, x2 - x1);
    const arrowSize = 5;
    ctx.beginPath();
    ctx.moveTo(x2 - 30, y2);
    ctx.lineTo(
        x2 - 30 - arrowSize * Math.cos(angle - Math.PI / 6),
        y2 - arrowSize * Math.sin(angle - Math.PI / 6)
    );
    ctx.lineTo(
        x2 - 30 - arrowSize * Math.cos(angle + Math.PI / 6),
        y2 + arrowSize * Math.sin(angle + Math.PI / 6)
    );
    ctx.closePath();
    ctx.fillStyle = type === 'contradiction' ? '#dc3545' : '#adb5bd';
    ctx.fill();
};

// 从全局对象调用路径可视化函数（兜底）
window.zoomPathGraph = function(scaleFactor) {
    if (window.PathVisual && window.PathVisual.zoomPathGraph) {
        window.PathVisual.zoomPathGraph(scaleFactor);
    }
};

window.zoomInPathGraph = function() {
    if (window.PathVisual && window.PathVisual.zoomInPathGraph) {
        window.PathVisual.zoomInPathGraph();
    }
};

window.zoomOutPathGraph = function() {
    if (window.PathVisual && window.PathVisual.zoomOutPathGraph) {
        window.PathVisual.zoomOutPathGraph();
    }
};

window.resetPathGraph = function() {
    if (window.PathVisual && window.PathVisual.resetPathGraph) {
        window.PathVisual.resetPathGraph();
    }
};

window.redrawPathGraph = function() {
    if (window.PathVisual && window.PathVisual.redrawPathGraph) {
        window.PathVisual.redrawPathGraph();
    }
};

// 添加节点交互
function addNodeInteraction(ctx, canvas) {
    canvas.addEventListener('click', function(e) {
        const rect = canvas.getBoundingClientRect();
        const x = e.clientX - rect.left;
        const y = e.clientY - rect.top;

        console.log('Canvas clicked at:', x, y);

        // 简单的节点检测
        const nodes = [
            { x: 100, y: 150, label: 'doc1' },
            { x: 300, y: 100, label: 'doc2' },
            { x: 300, y: 200, label: 'contradiction' }
        ];

        nodes.forEach(node => {
            const dx = x - node.x;
            const dy = y - node.y;
            const distance = Math.sqrt(dx * dx + dy * dy);

            if (distance <= 30) {
                console.log('Node clicked:', node.label);
                showNodeDetail(node.label);
            }
        });
    });
}

// 显示节点详情
function showNodeDetail(nodeLabel) {
    const details = {
        'doc1': {
            title: '文档1 - 门诊记录',
            content: '患者主诉发热3天，体温最高39.5°C',
            type: 'event',
            time: '2024-01-01 10:00'
        },
        'doc2': {
            title: '文档2 - 体温单',
            content: '记录显示第1天体温正常（36.5°C）',
            type: 'event',
            time: '2024-01-01 08:00'
        },
        'contradiction': {
            title: '矛盾节点',
            content: '主诉发热3天但体温单显示第1天体温正常',
            type: 'temporal',
            time: '2024-01-03 15:00'
        }
    };

    const detail = details[nodeLabel];
    if (detail) {
        console.log('Node detail:', detail);
        alert(`节点: ${nodeLabel}\n\n标题: ${detail.title}\n内容: ${detail.content}\n时间: ${detail.time}`);
    }
}

// 过滤结果
emrApp.filterResults = function(query) {
    console.log('Filtering results by:', query);
    // TODO: 实现实际的过滤逻辑
};
