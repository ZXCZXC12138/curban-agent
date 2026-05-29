import { Database, Activity, Workflow, Zap, Sparkles } from "lucide-react";

export const WORKFLOW_STEPS = [
  { id: "intent", label: "意图识别", icon: Sparkles },
  { id: "policy", label: "策略检索", icon: Database },
  { id: "plan", label: "工作流编排", icon: Workflow },
  { id: "gh_a1", label: "几何 A1", icon: Workflow },
  { id: "gh_a2", label: "几何 A2", icon: Workflow },
  { id: "eval", label: "性能核算", icon: Activity },
  { id: "check", label: "约束检查", icon: Activity },
  { id: "optimize", label: "帕累托优化", icon: Zap },
  { id: "summary", label: "汇总输出", icon: Sparkles }
];
