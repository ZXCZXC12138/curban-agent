import React, { useState, useEffect, useRef } from "react";
import SideNav from "./chat/SideNav";
import HeaderBar from "./chat/HeaderBar";
import MessageStream from "./chat/MessageStream";
import InputControls from "./chat/InputControls";
import ControlSidebar from "./chat/ControlSidebar";
import { formatPlainText } from "../lib/formatPlainText";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://127.0.0.1:8000";
const WS_BASE = process.env.NEXT_PUBLIC_WS_BASE || "ws://127.0.0.1:8000/ws";

// 固定 24h 格式，避免 SSR 与客户端 locale 不同导致 hydration 不一致（13:45 vs 01:45 PM）
const timeLabel = (d) => {
  const h = d.getHours(), m = d.getMinutes();
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}`;
};

const ChatInterface = () => {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content: '您好，我是 ZeroCarbon Planner，零碳园区规划助手。\n\n我可以协助您：\n1. 碳排放核算与性能评估\n2. 能源系统与可再生能源配置\n3. 绿色建筑与围护结构参数咨询\n4. 交通与基础设施低碳方案\n5. 政策与行业标准查询\n\n如需完整方案（形体参数、三目标核算、帕累托优化），请说明地块位置与约束。',
      time: timeLabel(new Date())
    }
  ]);
  const [inputValue, setInputValue] = useState('');
  const [currentStage, setCurrentStage] = useState(null);
  const [connectionState, setConnectionState] = useState('checking');
  const [isProcessing, setIsProcessing] = useState(false);
  
  const chatEndRef = useRef(null);
  const autoSentRef = useRef(false);
  const eventEmittedThisTurn = useRef(new Set());

  // ... (保留原有 WebSocket/HTTP 逻辑，此处省略重复代码以聚焦 UI) ...
  // 为节省输出篇幅，逻辑部分复用之前的 handleAction / handleServerEvent / useEffect
  // 仅在渲染部分应用新样式

  const timestamp = () => timeLabel(new Date());
  const pushMessage = (message) => {
    const next = { time: timestamp(), ...message };
    if (typeof next.content === 'string') {
      next.content = formatPlainText(next.content);
    }
    setMessages((prev) => [...prev, next]);
  };

  const buildHistory = (extraUser) => {
    const turns = messages
      .filter((m) => m.role === 'user' || m.role === 'assistant')
      .map((m) => ({ role: m.role, content: m.content || '' }))
      .filter((m) => m.content.trim());
    if (extraUser) turns.push({ role: 'user', content: extraUser });
    return turns.slice(-12);
  };

  const pushGeometryResult = (geo) => {
    if (!geo || typeof geo !== 'object') return;
    const nnInput = geo.nn_input || geo.nnInput;
    const nnOutput = geo.nn_output || geo.nnOutput || geo.geometry_vars;
    if (!nnInput && !nnOutput) return;
    pushMessage({ role: 'assistant', type: 'geometry_proxy', nnInput, nnOutput });
  };

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  useEffect(() => {
    const checkHealth = async () => {
      try {
        await fetch(`${API_BASE}/health`);
        setConnectionState('connected');
      } catch {
        setConnectionState('error');
      }
    };
    checkHealth();
    const t = setInterval(checkHealth, 30000);
    return () => clearInterval(t);
  }, []);

  // 复用 handleAction (略微简化展示)
  const handleAction = async (val) => {
    if (!val.trim()) return;
    eventEmittedThisTurn.current = new Set();
    pushMessage({ role: 'user', content: val });
    setInputValue('');
    setIsProcessing(true);
    setCurrentStage('intent');

    const history = buildHistory(val);
    const ws = new WebSocket(WS_BASE);
    ws.onopen = () => ws.send(JSON.stringify({ message: val, history }));
    ws.onmessage = (evt) => {
        try {
            const msg = JSON.parse(evt.data);
            handleServerEvent(msg);
            if (msg.event === 'complete') { ws.close(); setIsProcessing(false); }
        } catch (_) { /* ignore */ }
    };
    ws.onclose = () => { setIsProcessing(false); };
        ws.onerror = () => {
        // Fallback HTTP（完整规划可能较久，超时 120 秒）
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), 120000);
        fetch(`${API_BASE}/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: val, history: buildHistory(val) }),
            signal: controller.signal,
        })
            .then(res => {
                clearTimeout(timeoutId);
                return res.json().then(data => ({ ok: res.ok, data }));
            })
            .then(({ ok, data }) => {
                if (!ok && data.detail) {
                    pushMessage({ role: 'assistant', content: `服务返回：${typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail)}` });
                } else {
                    // 按执行顺序依次展示各阶段结果，而非只展示第一项
                    if (data.retrieval) handleServerEvent({ event: 'policy_selected', data: data.retrieval });
                    if (data.execution_plan) handleServerEvent({ event: 'plan_ready', data: data.execution_plan });
                    const artifacts = data.artifacts || {};
                    if (artifacts.geometry) handleServerEvent({ event: 'nn_geometry_done', data: artifacts.geometry });
                    if (artifacts.metrics) handleServerEvent({ event: 'metrics_computed', data: artifacts.metrics });
                    if (data.status && 'constraints_ok' in data.status) handleServerEvent({ event: 'constraints_checked', data: { constraints_ok: data.status.constraints_ok } });
                    if (artifacts.pareto?.pareto_solutions) handleServerEvent({ event: 'pareto_ready', data: artifacts.pareto });
                    else if (data.summary?.pareto?.length) handleServerEvent({ event: 'pareto_ready', data: { pareto_solutions: data.summary.pareto } });
                    if (data.summary?.message) handleServerEvent({ event: 'summary', data: data.summary });
                    if (!data.summary && !data.retrieval && !data.execution_plan && !artifacts.geometry && !artifacts.metrics) {
                        const fallback = data.intent_slots ? '已理解你的意图，如需规划方案可继续说明需求。' : '收到，请稍候。';
                        pushMessage({ role: 'assistant', content: fallback });
                    }
                }
                setIsProcessing(false);
            })
            .catch((err) => {
                clearTimeout(timeoutId);
                setIsProcessing(false);
                const isTimeout = err.name === 'AbortError';
                pushMessage({ role: 'assistant', content: isTimeout ? '请求超时，完整规划耗时较长或服务未就绪，请稍后重试或先做参数咨询。' : '网络异常，请检查后端是否启动或稍后重试。' });
            });
    };
  };

  const appendStageProgress = (stageLabel, description) => {
    setMessages((prev) => {
      const last = prev[prev.length - 1];
      const newStage = { stageLabel, description };
      if (last?.role === 'assistant' && last?.type === 'stage_progress' && Array.isArray(last.stages)) {
        return [...prev.slice(0, -1), { ...last, stages: [...last.stages, newStage], time: timeLabel(new Date()) }];
      }
      return [...prev, { role: 'assistant', type: 'stage_progress', stages: [newStage], time: timeLabel(new Date()) }];
    });
  };

  const handleServerEvent = (msg) => {
      if (msg.event === 'intent_slots_ready') setCurrentStage('intent');
      if (msg.event === 'policy_selected') {
        if (eventEmittedThisTurn.current.has('policy_selected')) return;
        eventEmittedThisTurn.current.add('policy_selected');
        setCurrentStage('policy');
        pushMessage({ role: 'assistant', type: 'rag', ...msg.data });
      }
      if (msg.event === 'plan_ready') {
        if (eventEmittedThisTurn.current.has('plan_ready')) return;
        eventEmittedThisTurn.current.add('plan_ready');
        setCurrentStage('plan');
        pushMessage({ role: 'assistant', type: 'plan', plan: msg.data });
      }
      if (msg.event === 'nn_geometry_done') {
        if (eventEmittedThisTurn.current.has('nn_geometry_done')) return;
        eventEmittedThisTurn.current.add('nn_geometry_done');
        setCurrentStage('gh_a1');
        appendStageProgress('形体映射', '几何代理已执行');
        pushGeometryResult(msg.data);
      }
      if (msg.event === 'geometry_a1_done') { setCurrentStage('gh_a1'); appendStageProgress('几何 A1', 'Rhino 选线 + Grasshopper 定义已执行'); }
      if (msg.event === 'geometry_a2_done') { setCurrentStage('gh_a2'); appendStageProgress('几何 A2', 'Grasshopper 形体生成已完成'); }
      if (msg.event === 'geometry_vars_ready') { setCurrentStage('eval'); appendStageProgress('几何变量', '几何变量已推导完成'); }
      if (msg.event === 'constraints_checked') {
        setCurrentStage('check');
        appendStageProgress('约束检查', msg.data?.constraints_ok ? '约束检查通过' : '部分约束未满足');
      }
      if (msg.event === 'kg_persisted') appendStageProgress('持久化', '方案与指标已写入知识库');
      if (msg.event === 'metrics_computed') {
        if (eventEmittedThisTurn.current.has('metrics_computed')) return;
        eventEmittedThisTurn.current.add('metrics_computed');
        setCurrentStage('eval');
        pushMessage({ role: 'assistant', type: 'metrics', values: msg.data });
      }
      if (msg.event === 'pareto_ready') {
        if (eventEmittedThisTurn.current.has('pareto_ready')) return;
        eventEmittedThisTurn.current.add('pareto_ready');
        setCurrentStage('optimize');
        appendStageProgress('Pareto 优化', '帕累托前沿已生成');
        if (msg.data?.bounds || msg.data?.objectives) {
          pushMessage({ role: 'assistant', type: 'decision_params', bounds: msg.data.bounds, objectives: msg.data.objectives });
        }
        pushMessage({ role: 'assistant', type: 'pareto', data: msg.data?.pareto_solutions });
      }
      if (msg.event === 'summary') {
        if (eventEmittedThisTurn.current.has('summary')) return;
        eventEmittedThisTurn.current.add('summary');
        setCurrentStage('summary');
        const summary = msg.data || {};
        if (summary.message) pushMessage({ role: 'assistant', content: summary.message });
        if (summary.metrics && Object.keys(summary.metrics).length) {
          pushMessage({ role: 'assistant', type: 'metrics', values: summary.metrics });
        }
        const paretoList = summary.pareto || summary.pareto_solutions;
        if (Array.isArray(paretoList) && paretoList.length) {
          pushMessage({ role: 'assistant', type: 'pareto', data: paretoList });
        }
      }
  };

  return (
    <div className="flex h-screen w-full bg-[var(--bg-app)] text-[var(--text-main)] font-sans">
      <SideNav connectionState={connectionState} />
      
      <main className="flex-1 flex flex-col min-w-0 m-4 rounded-[24px] bg-white shadow-sm overflow-hidden relative border border-[var(--border-subtle)]">
        <HeaderBar currentStage={currentStage} />
        
        <div className="flex-1 overflow-hidden relative flex flex-col">
          <MessageStream messages={messages} chatEndRef={chatEndRef} isProcessing={isProcessing} />
          <InputControls inputValue={inputValue} setInputValue={setInputValue} onSend={handleAction} isProcessing={isProcessing} />
        </div>
      </main>

      <ControlSidebar />
    </div>
  );
};

export default ChatInterface;
