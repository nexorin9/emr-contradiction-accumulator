// Path visualization example data
// 矛盾传播路径可视化示例数据

// 示例 1: 心梗病例的矛盾传播路径
const exampleCardiacPatient = {
    patient_id: "P001",
    analysis_time: "2024-01-15 10:30:00",
    document_count: 5,
    contradiction_count: 3,
    max_path_length: 3,
    affected_events: 4,
    high_risk_count: 1,
    risk_score: 7.5,
    nodes: [
        { id: "doc_outpatient", type: "document", label: "门诊记录", x: 200, y: 100 },
        { id: "doc_emergency", type: "document", label: "急诊记录", x: 200, y: 200 },
        { id: "doc_inpatient", type: "document", label: "住院记录", x: 200, y: 300 },
        { id: "diag_mi", type: "diagnosis", label: "急性心肌梗死", x: 400, y: 200 },
        { id: "tx_stent", type: "treatment", label: "支架植入", x: 600, y: 150 },
        { id: "tx_med", type: "treatment", label: "药物治疗", x: 600, y: 250 },
        { id: "contra_temporal", type: "temporal", label: "时间矛盾", x: 400, y: 50, isContradiction: true },
        { id: "contra_numerical", type: "numerical", label: "数值矛盾", x: 400, y: 350, isContradiction: true },
        { id: "contra_logical", type: "logical", label: "逻辑矛盾", x: 300, y: 200, isContradiction: true }
    ],
    edges: [
        { source: "doc_outpatient", target: "diag_mi", type: "supports", weight: 1.5 },
        { source: "doc_emergency", target: "diag_mi", type: "confirms", weight: 2 },
        { source: "doc_inpatient", target: "diag_mi", type: "refines", weight: 1.2 },
        { source: "diag_mi", target: "tx_stent", type: "indicates", type: "causal", weight: 2.5 },
        { source: "diag_mi", target: "tx_med", type: "indicates", type: "causal", weight: 2 },
        { source: "doc_outpatient", target: "contra_temporal", type: "contains", weight: 1 },
        { source: "doc_emergency", target: "contra_numerical", type: "contains", weight: 1 },
        { source: "contra_temporal", target: "diag_mi", type: "affects", type: "causal", weight: 1.5 },
        { source: "contra_numerical", target: "tx_med", type: "affects", type: "causal", weight: 1.5 }
    ],
    contradictions: [
        {
            id: "contra_temporal",
            type: "TEMPORAL",
            severity: 3,
            path: ["doc_outpatient", "diag_mi"],
            explanation: "主诉胸痛2小时但心电图记录显示症状发生于4小时前",
            risk_score: 4.5
        },
        {
            id: "contra_numerical",
            type: "NUMERICAL",
            severity: 4,
            path: ["doc_emergency", "diag_mi", "tx_med"],
            explanation: "血压180/110mmHg但医嘱未调整降压药剂量",
            risk_score: 6.0
        },
        {
            id: "contra_logical",
            type: "LOGICAL",
            severity: 5,
            path: ["doc_inpatient", "diag_mi", "tx_stent"],
            explanation: "诊断心梗但没有进行心电图检查记录",
            risk_score: 8.0
        }
    ]
};

// 示例 2: 肺炎病例
const examplePneumoniaPatient = {
    patient_id: "P002",
    analysis_time: "2024-01-16 14:20:00",
    document_count: 4,
    contradiction_count: 1,
    max_path_length: 2,
    affected_events: 2,
    high_risk_count: 0,
    risk_score: 3.2,
    nodes: [
        { id: "doc_er", type: "document", label: "急诊记录", x: 150, y: 150 },
        { id: "doc_lab", type: "document", label: "检验报告", x: 150, y: 250 },
        { id: "diag_pneumonia", type: "diagnosis", label: "社区获得性肺炎", x: 350, y: 200 },
        { id: "tx_antibiotics", type: "treatment", label: "抗生素治疗", x: 550, y: 200 },
        { id: "contra_num", type: "numerical", label: "白细胞矛盾", x: 350, y: 50, isContradiction: true }
    ],
    edges: [
        { source: "doc_er", target: "diag_pneumonia", type: "supports", weight: 1.5 },
        { source: "doc_lab", target: "diag_pneumonia", type: "confirms", weight: 1.8 },
        { source: "diag_pneumonia", target: "tx_antibiotics", type: "indicates", type: "causal", weight: 2 },
        { source: "doc_lab", target: "contra_num", type: "contains", weight: 1 },
        { source: "contra_num", target: "diag_pneumonia", type: "affects", type: "causal", weight: 1.2 }
    ],
    contradictions: [
        {
            id: "contra_num",
            type: "NUMERICAL",
            severity: 2,
            path: ["doc_lab", "diag_pneumonia"],
            explanation: "白细胞计数 12.5 x10^9/L 但诊断未提及感染指标",
            risk_score: 3.2
        }
    ]
};

// 示例 3: 无明显矛盾的正常病历
const exampleNormalPatient = {
    patient_id: "P003",
    analysis_time: "2024-01-17 09:15:00",
    document_count: 3,
    contradiction_count: 0,
    max_path_length: 0,
    affected_events: 0,
    high_risk_count: 0,
    risk_score: 0.0,
    nodes: [
        { id: "doc_followup", type: "document", label: "复诊记录", x: 200, y: 150 },
        { id: "diag_hypertension", type: "diagnosis", label: "高血压", x: 400, y: 150 },
        { id: "tx_medication", type: "treatment", label: "降压治疗", x: 600, y: 150 }
    ],
    edges: [
        { source: "doc_followup", target: "diag_hypertension", type: "confirms", weight: 1.5 },
        { source: "diag_hypertension", target: "tx_medication", type: "indicates", type: "causal", weight: 2 }
    ],
    contradictions: []
};

// 示例 4: 复杂的多路径矛盾
const exampleComplexPatient = {
    patient_id: "P004",
    analysis_time: "2024-01-18 16:45:00",
    document_count: 7,
    contradiction_count: 5,
    max_path_length: 4,
    affected_events: 6,
    high_risk_count: 2,
    risk_score: 8.5,
    nodes: [
        { id: "doc_comp1", type: "document", label: "组件1", x: 100, y: 100 },
        { id: "doc_comp2", type: "document", label: "组件2", x: 100, y: 200 },
        { id: "doc_comp3", type: "document", label: "组件3", x: 100, y: 300 },
        { id: "diag_complex", type: "diagnosis", label: "复杂诊断", x: 300, y: 200 },
        { id: "tx_plan_a", type: "treatment", label: "方案A", x: 500, y: 150 },
        { id: "tx_plan_b", type: "treatment", label: "方案B", x: 500, y: 250 },
        { id: "tx_plan_c", type: "treatment", label: "方案C", x: 500, y: 350 },
        { id: "contra1", type: "temporal", label: "时间", x: 300, y: 50, isContradiction: true },
        { id: "contra2", type: "numerical", label: "数值", x: 300, y: 125, isContradiction: true },
        { id: "contra3", type: "logical", label: "逻辑", x: 300, y: 275, isContradiction: true },
        { id: "contra4", type: "logical", label: "矛盾4", x: 300, y: 350, isContradiction: true },
        { id: "contra5", type: "numerical", label: "矛盾5", x: 300, y: 450, isContradiction: true }
    ],
    edges: [
        { source: "doc_comp1", target: "diag_complex", type: "supports", weight: 1.2 },
        { source: "doc_comp2", target: "diag_complex", type: "confirms", weight: 1.5 },
        { source: "doc_comp3", target: "diag_complex", type: "refines", weight: 1.0 },
        { source: "diag_complex", target: "tx_plan_a", type: "indicates", type: "causal", weight: 2 },
        { source: "diag_complex", target: "tx_plan_b", type: "indicates", type: "causal", weight: 2 },
        { source: "diag_complex", target: "tx_plan_c", type: "indicates", type: "causal", weight: 1.8 },
        { source: "doc_comp1", target: "contra1", type: "contains", weight: 1 },
        { source: "doc_comp1", target: "contra2", type: "contains", weight: 1 },
        { source: "doc_comp2", target: "contra3", type: "contains", weight: 1 },
        { source: "doc_comp2", target: "contra4", type: "contains", weight: 1 },
        { source: "doc_comp3", target: "contra5", type: "contains", weight: 1 },
        { source: "contra1", target: "diag_complex", type: "affects", type: "causal", weight: 1.3 },
        { source: "contra2", target: "diag_complex", type: "affects", type: "causal", weight: 1.4 },
        { source: "contra3", target: "tx_plan_a", type: "affects", type: "causal", weight: 1.6 },
        { source: "contra4", target: "tx_plan_b", type: "affects", type: "causal", weight: 1.5 },
        { source: "contra5", target: "tx_plan_c", type: "affects", type: "causal", weight: 1.2 }
    ],
    contradictions: [
        { id: "contra1", type: "TEMPORAL", severity: 3, path: ["doc_comp1", "diag_complex"], risk_score: 4.2 },
        { id: "contra2", type: "NUMERICAL", severity: 4, path: ["doc_comp1", "diag_complex"], risk_score: 5.5 },
        { id: "contra3", type: "LOGICAL", severity: 5, path: ["doc_comp2", "tx_plan_a"], risk_score: 7.8 },
        { id: "contra4", type: "LOGICAL", severity: 4, path: ["doc_comp2", "tx_plan_b"], risk_score: 6.2 },
        { id: "contra5", type: "NUMERICAL", severity: 3, path: ["doc_comp3", "tx_plan_c"], risk_score: 4.8 }
    ]
};

// 示例数据集合
const exampleData = {
    cardiac: exampleCardiacPatient,
    pneumonia: examplePneumoniaPatient,
    normal: exampleNormalPatient,
    complex: exampleComplexPatient
};

// 从分析结果生成可视化数据
function generateVisualizationData(analysisResult) {
    const nodes = [];
    const edges = [];
    const contradictions = [];

    // 添加文档节点
    (analysisResult.documents || []).forEach((doc, index) => {
        nodes.push({
            id: `doc_${index}`,
            type: 'document',
            label: doc.id || `文档 ${index + 1}`,
            x: 150 + (index % 3) * 100,
            y: 100 + Math.floor(index / 3) * 80
        });
    });

    // 添加诊断节点
    (analysisResult.diagnoses || []).forEach((diag, index) => {
        nodes.push({
            id: `diag_${index}`,
            type: 'diagnosis',
            label: diag.name || `诊断 ${index + 1}`,
            x: 400 + (index % 2) * 150,
            y: 150 + Math.floor(index / 2) * 100
        });
    });

    // 添加治疗节点
    (analysisResult.treatments || []).forEach((tx, index) => {
        nodes.push({
            id: `tx_${index}`,
            type: 'treatment',
            label: tx.name || `治疗 ${index + 1}`,
            x: 700 + (index % 2) * 150,
            y: 200 + Math.floor(index / 2) * 80
        });
    });

    // 添加矛盾节点
    (analysisResult.contradictions || []).forEach((contra, index) => {
        const typeMap = {
            'TEMPORAL': 'temporal',
            'NUMERICAL': 'numerical',
            'LOGICAL': 'logical',
            'SEMANTIC': 'logical'
        };

        nodes.push({
            id: `contra_${index}`,
            type: typeMap[contra.type] || 'contradiction',
            label: `${contra.type || '矛盾'} ${index + 1}`,
            x: 400,
            y: 50 + index * 80,
            isContradiction: true
        });

        contradictions.push({
            id: contra.id || `contra_${index}`,
            type: contra.type,
            node_id: contra.node_id || `doc_0`
        });

        // 添加边：文档 -> 矛盾
        if (contra.document_id) {
            edges.push({
                source: contra.document_id,
                target: `contra_${index}`,
                type: 'contains',
                weight: 1
            });
        }

        // 添加边：矛盾 -> 影响的节点
        if (contra.affected_node) {
            edges.push({
                source: `contra_${index}`,
                target: contra.affected_node,
                type: 'causal',
                weight: 1.5
            });
        }
    });

    // 添加因果边：文档 -> 诊断
    nodes.forEach(node => {
        if (node.type === 'diagnosis') {
            // 查找关联的文档
            nodes.forEach(sourceNode => {
                if (sourceNode.type === 'document') {
                    edges.push({
                        source: sourceNode.id,
                        target: node.id,
                        type: 'contains',
                        weight: 1.2
                    });
                }
            });
        }

        // 添加因果边：诊断 -> 治疗
        if (node.type === 'treatment') {
            nodes.forEach(sourceNode => {
                if (sourceNode.type === 'diagnosis') {
                    edges.push({
                        source: sourceNode.id,
                        target: node.id,
                        type: 'causal',
                        weight: 2
                    });
                }
            });
        }
    });

    return {
        patient_id: analysisResult.patient_id || '未知患者',
        analysis_time: analysisResult.analysis_time || new Date().toISOString(),
        nodes: nodes,
        edges: edges,
        contradictions: contradictions
    };
}

// 暴露全局对象
window.PathData = {
    exampleCardiacPatient: exampleCardiacPatient,
    examplePneumoniaPatient: examplePneumoniaPatient,
    exampleNormalPatient: exampleNormalPatient,
    exampleComplexPatient: exampleComplexPatient,
    exampleData: exampleData,
    generateVisualizationData: generateVisualizationData
};
