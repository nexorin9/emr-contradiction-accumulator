// Path visualization component for emr-contradiction-accumulator
// 矛盾传播路径可视化组件

// 缩放和平移状态
let currentScale = 1;
let translateX = 0;
let translateY = 0;
let canvasElement = null;
let ctxElement = null;
let currentNodes = [];
let currentEdges = [];
let currentContradictions = [];

// 初始化路径可视化
function initPathVisualization(data) {
    const canvas = document.getElementById('path-graph');
    if (!canvas) return null;

    const ctx = canvas.getContext('2d');
    if (!ctx) return null;

    // 初始化状态
    canvasElement = canvas;
    ctxElement = ctx;
    currentNodes = [];
    currentEdges = [];
    currentContradictions = [];
    currentScale = 1;
    translateX = 0;
    translateY = 0;

    // 设置画布尺寸
    canvas.width = canvas.offsetWidth;
    canvas.height = canvas.offsetHeight || 300;

    // 渲染数据
    const visualizationData = data || {
        nodes: [
            { id: 'doc1', type: 'document', label: 'doc1', x: 100, y: 150 },
            { id: 'doc2', type: 'document', label: 'doc2', x: 300, y: 100 },
            { id: 'contra1', type: 'contradiction', label: 'TIME', x: 500, y: 150, isContradiction: true },
        ],
        edges: [
            { source: 'doc1', target: 'contra1' },
            { source: 'doc2', target: 'contra1' },
        ]
    };

    drawPathGraph(ctx, visualizationData);

    return {
        canvas: canvas,
        data: visualizationData,
        redraw: function(newData) {
            drawPathGraph(ctx, newData);
        }
    };
}

// 初始化带状态的路径可视化（用于完整页面）
function initPathVisualizationWithState(ctx, canvas, nodes, edges, contradictions) {
    canvasElement = canvas;
    ctxElement = ctx;
    currentNodes = nodes || [];
    currentEdges = edges || [];
    currentContradictions = contradictions || [];
    currentScale = 1;
    translateX = 0;
    translateY = 0;

    // 设置画布尺寸
    const container = canvas.parentElement;
    canvas.width = container.clientWidth;
    canvas.height = 600;

    // 绘制图
    drawGraph(ctx, canvas, nodes, edges, contradictions);

    // 添加交互
    addCanvasInteraction(ctx, canvas);

    return canvas;
}

// 绘制图（带缩放和平移）
function drawGraph(ctx, canvas, nodes, edges, contradictions) {
    const width = canvas.width;
    const height = canvas.height;

    ctx.clearRect(0, 0, width, height);

    // 保存状态
    ctx.save();

    // 应用变换
    ctx.translate(translateX + width / 2, translateY + height / 2);
    ctx.scale(currentScale, currentScale);

    // 居中偏移
    ctx.translate(-width / 2, -height / 2);

    // 绘制边
    edges.forEach(edge => {
        const sourceNode = nodes.find(n => n.id === edge.source);
        const targetNode = nodes.find(n => n.id === edge.target);

        if (sourceNode && targetNode) {
            ctx.beginPath();
            ctx.moveTo(sourceNode.x, sourceNode.y);
            ctx.lineTo(targetNode.x, targetNode.y);
            ctx.strokeStyle = edge.type === 'causal' ? '#dc3545' : '#adb5bd';
            ctx.lineWidth = edge.weight || 2;
            ctx.stroke();

            // 箭头
            if (edge.type === 'causal') {
                const angle = Math.atan2(targetNode.y - sourceNode.y, targetNode.x - sourceNode.x);
                const arrowSize = 10;
                const arrowX = targetNode.x - arrowSize * Math.cos(angle - Math.PI / 6);
                const arrowY = targetNode.y - arrowSize * Math.sin(angle - Math.PI / 6);
                const arrowX2 = targetNode.x - arrowSize * Math.cos(angle + Math.PI / 6);
                const arrowY2 = targetNode.y - arrowSize * Math.sin(angle + Math.PI / 6);

                ctx.beginPath();
                ctx.moveTo(targetNode.x, targetNode.y);
                ctx.lineTo(arrowX, arrowY);
                ctx.lineTo(arrowX2, arrowY2);
                ctx.closePath();
                ctx.fillStyle = '#dc3545';
                ctx.fill();
            }
        }
    });

    // 绘制节点
    nodes.forEach(node => {
        drawNode(ctx, node.x, node.y, node.label, node.type, node.id, contradictions);
    });

    // 恢复状态
    ctx.restore();
}

// 绘制路径图
function drawPathGraph(ctx, data) {
    // 清空画布
    ctx.clearRect(0, 0, ctx.canvas.width, ctx.canvas.height);

    // 绘制边（线）
    if (data.edges) {
        data.edges.forEach(function(edge) {
            const sourceNode = findNode(data.nodes, edge.source);
            const targetNode = findNode(data.nodes, edge.target);

            if (sourceNode && targetNode) {
                drawEdge(ctx, sourceNode, targetNode, edge.type);
            }
        });
    }

    // 绘制节点
    if (data.nodes) {
        data.nodes.forEach(function(node) {
            drawNode(ctx, node);
        });
    }
}

// 查找节点
function findNode(nodes, nodeId) {
    return nodes.find(function(n) { return n.id === nodeId; });
}

// 绘制边
function drawEdge(ctx, source, target, type) {
    const start = { x: source.x, y: source.y };
    const end = { x: target.x, y: target.y };

    ctx.beginPath();
    ctx.moveTo(start.x + 30, start.y);
    ctx.lineTo(end.x - 30, end.y);
    ctx.strokeStyle = type === 'causal' ? '#dc3545' : '#adb5bd';
    ctx.lineWidth = 2;
    ctx.stroke();

    // 绘制箭头
    const angle = Math.atan2(end.y - start.y, end.x - start.x);
    const arrowSize = 8;
    const arrowX = end.x - arrowSize * Math.cos(angle - Math.PI / 6);
    const arrowY = end.y - arrowSize * Math.sin(angle - Math.PI / 6);
    const arrowX2 = end.x - arrowSize * Math.cos(angle + Math.PI / 6);
    const arrowY2 = end.y - arrowSize * Math.sin(angle + Math.PI / 6);

    ctx.beginPath();
    ctx.moveTo(end.x - 30, end.y);
    ctx.lineTo(arrowX, arrowY);
    ctx.lineTo(arrowX2, arrowY2);
    ctx.closePath();
    ctx.fillStyle = type === 'causal' ? '#dc3545' : '#adb5bd';
    ctx.fill();
}

// 绘制节点
function drawNode(ctx, node) {
    const isContradiction = node.isContradiction || node.type === 'contradiction';
    const radius = isContradiction ? 25 : 30;
    const color = isContradiction ? '#dc3545' : '#6c757d';

    // 绘制圆形
    ctx.beginPath();
    ctx.arc(node.x, node.y, radius, 0, 2 * Math.PI);
    ctx.fillStyle = color;
    ctx.fill();

    // 绘制文字
    ctx.fillStyle = '#fff';
    ctx.font = isContradiction ? 'bold 11px Arial' : '12px Arial';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(node.label, node.x, node.y);

    // 如果是矛盾节点，添加红点
    if (isContradiction) {
        ctx.beginPath();
        ctx.arc(node.x + 20, node.y - 20, 5, 0, 2 * Math.PI);
        ctx.fillStyle = '#fff';
        ctx.fill();
    }
}

// 高亮节点
function highlightNode(visualization, nodeId) {
    if (!visualization || !visualization.data) return;

    // 清除之前的高亮（简化处理，重新绘制）
    drawPathGraph(visualization.canvas.getContext('2d'), visualization.data);
}

// 添加节点悬停效果
function addNodeHover(visualization) {
    if (!visualization || !visualization.canvas) return;

    const canvas = visualization.canvas;
    const ctx = canvas.getContext('2d');

    canvas.addEventListener('mousemove', function(e) {
        const rect = canvas.getBoundingClientRect();
        const mouseX = e.clientX - rect.left;
        const mouseY = e.clientY - rect.top;

        // 检查是否在节点上
        let hoveredNode = null;
        visualization.data.nodes.forEach(function(node) {
            const distance = Math.sqrt(
                Math.pow(mouseX - node.x, 2) +
                Math.pow(mouseY - node.y, 2)
            );

            if (distance < 25) {
                hoveredNode = node;
                highlightNode(visualization, node.id);
            }
        });

        // 恢复普通绘制（简化）
        drawPathGraph(ctx, visualization.data);
    });
}

// 示例数据
const examplePathData = {
    nodes: [
        { id: 'doc1', type: 'document', label: 'doc1', x: 100, y: 150 },
        { id: 'doc2', type: 'document', label: 'doc2', x: 300, y: 100 },
        { id: 'contra1', type: 'contradiction', label: 'TIME', x: 500, y: 150, isContradiction: true },
        { id: 'contra2', type: 'contradiction', label: 'NUM', x: 500, y: 250, isContradiction: true },
    ],
    edges: [
        { source: 'doc1', target: 'contra1' },
        { source: 'doc2', target: 'contra1' },
        { source: 'doc1', target: 'contra2' },
    ]
};

// 暴露全局函数
window.PathVisual = {
    initPathVisualization: initPathVisualization,
    drawPathGraph: drawPathGraph,
    exampleData: examplePathData,
    initPathVisualizationWithState: initPathVisualizationWithState,
    drawGraph: drawGraph,
    zoomPathGraph: zoomPathGraph,
    zoomInPathGraph: zoomInPathGraph,
    zoomOutPathGraph: zoomOutPathGraph,
    resetPathGraph: resetPathGraph,
    setPathData: setPathData,
    redrawPathGraph: redrawPathGraph
};

// ==================== 缩放和平移功能 ====================

// 放大
function zoomInPathGraph() {
    zoomPathGraph(1.2);
}

// 缩小
function zoomOutPathGraph() {
    zoomPathGraph(0.8);
}

// 缩放/缩放路径图
function zoomPathGraph(scaleFactor) {
    if (!canvasElement) return;

    currentScale = Math.max(0.5, Math.min(3.0, currentScale * scaleFactor));
    redrawPathGraph();
}

// 重置路径图
function resetPathGraph() {
    currentScale = 1;
    translateX = 0;
    translateY = 0;
    if (canvasElement) {
        redrawPathGraph();
    }
}

// 设置路径数据
function setPathData(nodes, edges, contradictions) {
    currentNodes = nodes || [];
    currentEdges = edges || [];
    currentContradictions = contradictions || [];
}

// 重绘路径图
function redrawPathGraph() {
    if (!canvasElement || !ctxElement) return;
    drawGraph(ctxElement, canvasElement, currentNodes, currentEdges, currentContradictions);
}

// 添加画布交互（拖拽和点击）
function addCanvasInteraction(ctx, canvas) {
    let isDragging = false;
    let dragStart = { x: 0, y: 0 };

    // 鼠标按下 - 开始拖拽
    canvas.addEventListener('mousedown', function(e) {
        isDragging = true;
        dragStart = { x: e.clientX - translateX, y: e.clientY - translateY };
        canvas.style.cursor = 'grabbing';
    });

    // 鼠标移动 - 拖拽画布
    canvas.addEventListener('mousemove', function(e) {
        if (isDragging) {
            translateX = e.clientX - dragStart.x;
            translateY = e.clientY - dragStart.y;
            redrawPathGraph();
        }

        // 悬停效果 - 检查鼠标下的节点
        const rect = canvas.getBoundingClientRect();
        const mouseX = e.clientX - rect.left;
        const mouseY = e.clientY - rect.top;

        // 简单的节点检测（需要考虑缩放和平移）
        let hoveredNode = null;
        for (let node of currentNodes) {
            const screenX = (node.x - canvas.width / 2) * currentScale + translateX + canvas.width / 2;
            const screenY = (node.y - canvas.height / 2) * currentScale + translateY + canvas.height / 2;
            const distance = Math.sqrt(Math.pow(mouseX - screenX, 2) + Math.pow(mouseY - screenY, 2));

            if (distance < 30 * currentScale) {
                hoveredNode = node;
                break;
            }
        }

        if (hoveredNode) {
            canvas.style.cursor = 'pointer';
            showNodeTooltip(ctx, canvas, hoveredNode, e.clientX, e.clientY);
        } else {
            canvas.style.cursor = isDragging ? 'grabbing' : 'grab';
            hideNodeTooltip();
        }
    });

    // 鼠标松开 - 结束拖拽
    canvas.addEventListener('mouseup', function() {
        isDragging = false;
        canvas.style.cursor = 'grab';
    });

    // 点击节点
    canvas.addEventListener('click', function(e) {
        const rect = canvas.getBoundingClientRect();
        const mouseX = e.clientX - rect.left;
        const mouseY = e.clientY - rect.top;

        for (let node of currentNodes) {
            const screenX = (node.x - canvas.width / 2) * currentScale + translateX + canvas.width / 2;
            const screenY = (node.y - canvas.height / 2) * currentScale + translateY + canvas.height / 2;
            const distance = Math.sqrt(Math.pow(mouseX - screenX, 2) + Math.pow(mouseY - screenY, 2));

            if (distance < 30 * currentScale) {
                onNodeClick(node);
                break;
            }
        }
    });

    // 滚轮缩放
    canvas.addEventListener('wheel', function(e) {
        e.preventDefault();
        const zoomIntensity = 0.1;
        const deltaY = e.deltaY;
        const scaleFactor = deltaY > 0 ? (1 - zoomIntensity) : (1 + zoomIntensity);
        currentScale = Math.max(0.5, Math.min(3.0, currentScale * scaleFactor));
        redrawPathGraph();
    });
}

// 显示节点提示框
function showNodeTooltip(ctx, canvas, node, mouseX, mouseY) {
    // 创建或获取提示框
    let tooltip = document.getElementById('path-node-tooltip');
    if (!tooltip) {
        tooltip = document.createElement('div');
        tooltip.id = 'path-node-tooltip';
        tooltip.className = 'path-node-tooltip';
        document.body.appendChild(tooltip);
    }

    tooltip.innerHTML = `<strong>${node.label}</strong><br/>类型: ${node.type}`;
    tooltip.style.left = mouseX + 10 + 'px';
    tooltip.style.top = mouseY + 10 + 'px';
    tooltip.classList.add('show');
}

// 隐藏节点提示框
function hideNodeTooltip() {
    const tooltip = document.getElementById('path-node-tooltip');
    if (tooltip) {
        tooltip.classList.remove('show');
    }
}

// 节点点击处理
function onNodeClick(node) {
    console.log('Node clicked:', node);
    alert(`节点: ${node.label}\n类型: ${node.type}\nID: ${node.id}`);
}

// 绘制节点（带类型图标）
function drawNode(ctx, x, y, label, type, id, contradictions) {
    // 根据类型确定颜色和图标
    let color = '#6c757d'; // 默认灰色
    let icon = '📄'; // 默认文档图标

    if (type === 'contradiction') {
        color = '#dc3545'; // 红色 - 矛盾
        icon = '⚠️';
    } else if (type === 'temporal') {
        color = '#ffc107'; // 黄色 - 时间
        icon = '⏱';
    } else if (type === 'numerical') {
        color = '#0dcaf0'; // 蓝色 - 数值
        icon = '🔢';
    } else if (type === 'diagnosis') {
        color = '#6610f2'; // 紫色 - 诊断
        icon = '📋';
    } else if (type === 'treatment') {
        color = '#20c997'; // 青色 - 治疗
        icon = '💊';
    } else if (type === 'document') {
        color = '#6c757d'; // 灰色 - 文档
        icon = '📄';
    }

    // 检查是否是矛盾节点
    const isContradiction = type === 'contradiction' ||
        (contradictions && contradictions.some(c => c.node_id === id || c.id === id));

    if (isContradiction) {
        color = '#dc3545';
        icon = '⚠️';
    }

    // 绘制圆形节点
    ctx.beginPath();
    ctx.arc(x, y, 25, 0, 2 * Math.PI);
    ctx.fillStyle = color;
    ctx.fill();
    ctx.strokeStyle = '#fff';
    ctx.lineWidth = 3;
    ctx.stroke();

    // 绘制图标
    ctx.fillStyle = '#fff';
    ctx.font = 'bold 18px Arial';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(icon, x, y);

    // 绘制标签
    ctx.fillStyle = '#333';
    ctx.font = '12px Arial';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'top';
    ctx.fillText(label, x, y + 35);
}
