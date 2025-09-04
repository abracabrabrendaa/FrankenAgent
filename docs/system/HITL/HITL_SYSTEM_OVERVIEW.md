# HITL System Overview

**Human-In-The-Loop System Architecture & Implementation**

---

## 🎯 System Overview

The HITL (Human-In-The-Loop) system provides human supervision at specific pause points in workflows. It's designed with a **fail-fast philosophy** and **dedicated HITL nodes** rather than wrapping every node.

## 🏗️ System Architecture

```
Workflow Config → Graph Builder → HITL Node → LangGraph Interrupt → CLI Driver → Resume → Continue
```

### **Core Design Principles**

1. **Fail-Fast Philosophy**: Errors surface immediately rather than being silently handled
2. **Dedicated HITL Nodes**: Only `hitl_v2` nodes can interrupt workflows
3. **Pre/Post Node Gates**: HITL happens at workflow gates, not during active node execution
4. **Single Interrupt Path**: One clear path for human interaction

## 🔧 Core Components & Their Roles

### **1. HITL Node Type** (`hitl_v2`)
- **Purpose**: Dedicated nodes that pause workflows for human review
- **Location**: `core/frameworks/langgraph/node_types/hitl_nodes/hitl_node_type_plugin_v2.py`
- **Functionality**: 
  - Builds interrupt payload
  - Calls `langgraph.types.interrupt()` directly
  - Returns human decision data

### **2. Flow Controller**
- **Purpose**: Routes workflow after HITL decisions
- **Location**: `config/workflows/*.policy.yaml`
- **Functionality**: 
  - Evaluates policy rules after HITL nodes
  - Routes to next node based on human decision
  - Handles APPROVE/REFINE/EXIT logic

### **3. CLI Driver**
- **Purpose**: Handles human interaction during workflow pauses
- **Location**: `core/workflows/utils/hitl_cli_driver.py`
- **Functionality**: 
  - Detects interrupts
  - Prompts user with menu
  - Resumes workflow with human decision

## 🔄 Execution Flow

### **Phase 1: HITL Node Execution**
```
1. Workflow reaches HITL node (e.g., qa_hitl)
2. HITL node builds payload with context
3. Calls langgraph.interrupt(payload)
4. Workflow pauses, returns control to CLI
```

### **Phase 2: Human Interaction**
```
1. CLI Driver detects interrupt
2. Prompts user with menu from payload
3. User makes decision (APPROVE/REFINE/EXIT)
4. Decision stored in workflow state
```

### **Phase 3: Workflow Resume**
```
1. CLI Driver calls app.ainvoke(Command(resume=decision))
2. LangGraph resumes from exact same state
3. HITL node returns decision data
4. Flow controller routes to next node
```

## 🚫 Why We Don't Use HITL Wrappers

### **The Problem We Solved**

We initially tried to use HITL wrappers to give **every node** the ability to interrupt. However, this approach led to serious issues:

1. **Race Conditions**: Multiple nodes could interrupt simultaneously
2. **Display Conflicts**: Interrupts during active node execution caused display corruption
3. **Double Execution**: LangGraph by design resets a node when resuming after interruption
4. **Complex State Management**: Wrapper state got out of sync with node state

### **The Solution: Dedicated HITL Nodes**

Instead of wrapping every node, we use **dedicated HITL nodes** that:
- **Pause at workflow gates** (before/after major phases)
- **Don't interfere with active node execution**
- **Provide clean, predictable pause points**
- **Avoid LangGraph's node reset behavior**

## 🎯 Best Practices

### **1. Use HITL Nodes at Workflow Gates**
```json
{
  "name": "qa_hitl",
  "node_type": "hitl_v2",
  "hitl": {
    "enabled": true,
    "blocking": true
  },
  "config": {
    "prompt": "Review QA results. Proceed or refine?",
    "menu_config": {
      "options": ["APPROVE", "REFINE", "EXIT"]
    }
  }
}
```

### **2. Place HITL Nodes Strategically**
- **After major phases** (design, coding, QA)
- **Before critical decisions** (deployment, finalization)
- **At iteration boundaries** (refinement loops)

### **3. Use Flow Controller for Routing**
```yaml
rules:
  - when:
      expr_all:
        - "state.__current_node__ == 'qa_hitl'"
        - "state.user_decision == 'APPROVE'"
    goto: ["seal_hitl"]
  - when:
      expr_all:
        - "state.__current_node__ == 'qa_hitl'"
        - "state.user_decision == 'REFINE'"
    goto: ["bump_iteration"]
```

## 🔍 Configuration Example

### **Workflow with HITL**
```json
{
  "name": "agent_creation_hitl",
  "nodes": [
    {"name": "designer", "node_type": "langgraph_port"},
    {"name": "coder", "node_type": "langgraph_port"},
    {"name": "qa", "node_type": "langgraph_port"},
    {
      "name": "qa_hitl",
      "node_type": "hitl_v2",
      "hitl": {"enabled": true}
    }
  ]
}
```

### **Policy for HITL Decisions**
```yaml
rules:
  - when:
      expr_all:
        - "state.__current_node__ == 'qa_hitl'"
        - "state.user_decision == 'APPROVE'"
    goto: ["finalize"]
  - when:
      expr_all:
        - "state.__current_node__ == 'qa_hitl'"
        - "state.user_decision == 'REFINE'"
    goto: ["designer"]
```

## 🚀 Usage

### **Run with HITL**
```bash
LGV2=1 python cli_runner.py agent_creation_hitl --goal "build a simple word counter" --hitl
```

### **During Execution**
1. Workflow runs normally until HITL node
2. HITL node interrupts and waits for human input
3. Human makes decision via CLI menu
4. Workflow resumes and routes based on decision

## 📁 File Structure

```
core/frameworks/langgraph/node_types/hitl_nodes/
└── hitl_node_type_plugin_v2.py    # Main HITL implementation

core/workflows/utils/
└── hitl_cli_driver.py             # CLI interaction

config/workflows/
├── agent_creation_hitl.json       # Workflow config
└── agent_creation_hitl.policy.yaml # Routing policy
```

## 🎯 Key Benefits

1. **Clean Architecture**: Dedicated HITL nodes, no wrapper complexity
2. **Predictable Behavior**: HITL happens at workflow gates, not during execution
3. **No Race Conditions**: Single interrupt path per workflow phase
4. **LangGraph Compatible**: Works with LangGraph's execution model
5. **Easy Debugging**: Clear pause points and decision flow

---

**Last Updated**: January 2025  
**Status**: Production Ready  
**Architecture**: Dedicated HITL nodes with flow controller routing