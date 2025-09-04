# FrankenAgent - Multi-Framework Agent Exploration Platform

A **unified agentic framework exploration platform** that combines the most popular agentic frameworks using a single BaseAgent architecture. FrankenAgent allows you to explore different agentic approaches while maintaining consistent telemetry, memory, and tooling across all frameworks.

**More frameworks coming soon!** 🚀

## 🚀 Key Features

### Multi-Framework Support
- **LangGraph**: Native workflow orchestration with graph-based execution
- **AutoGen**: Compatibility mode with familiar AutoGen patterns  
- **CrewAI**: Team-based agent collaboration workflows (standalone for now)
- **More Coming Soon**: Additional frameworks being integrated

### Core Capabilities
- **Unified BaseAgent**: One brain, multiple framework adapters for consistent behavior
- **Agent Creation with LLMs**: Use `agent_creation_hitl` to create new agents using LLMs
- **Workflow Examples**: Pre-built workflows to learn from and get creative with
- **Configuration-Driven**: JSON-based workflow definitions
- **Plugin-Based Architecture**: Extensible node types and utilities
- **Human-in-the-Loop (HITL)**: Interactive workflow control and validation
- **Real-time Streaming**: Token-level streaming across all LLM providers
- **Universal LLM Support**: OpenAI, Claude, DeepSeek, Kimi, Ollama, and more
- **Session Management**: Persistent conversation state and history
- **Cost Controls**: Real-time token tracking and usage monitoring

### Advanced Features
- **Dual-Adapter Architecture**: Single brain, multiple framework adapters
- **Lazy Loading**: Performance optimization for agent components
- **Fail-Fast Error Handling**: Immediate error surfacing with rich context
- **Unified Debug System**: Single `LOG_LEVEL` control for all debug output
- **Memory Integration**: Enhanced memory management with context persistence

## 📋 Table of Contents

- [Installation](#installation)
- [Quick Start](#quick-start)
- [Usage](#usage)
- [Architecture](#architecture)
- [Configuration](#configuration)
- [Examples](#examples)
- [API Reference](#api-reference)
- [Contributing](#contributing)
- [License](#license)

## 🛠️ Installation

### Prerequisites
- Python 3.10+
- Git

### Setup

1. **Clone the repository**
```bash
git clone <repository-url>
cd workshop
```

2. **Activate virtual environment**
```bash
# Windows
source .venv/scripts/activate

# Linux/Mac
source .venv/bin/activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Environment Configuration**
Create a `.env` file in the project root:
```bash
# LLM Provider Configuration
OPENAI_API_KEY=your_openai_key
ANTHROPIC_API_KEY=your_claude_key
DEEPSEEK_API_KEY=your_deepseek_key

# Optional: Ollama for local models
OLLAMA_BASE_URL=http://localhost:11434

# Logging Level
LOG_LEVEL=INFO
```

## 🚀 Quick Start

### 1. Create Your First Agent
```bash
# Use agent_creation_hitl to create new agents using LLMs
python cli_runner.py agent_creation_hitl --goal "Create a blog post about AI"
```

### 2. Explore Workflow Examples
```bash
# List all available workflows to learn from
python cli_runner.py list

# Run example workflows to see how different frameworks work
python cli_runner.py rss_final  # RSS processing workflow
python cli_runner.py autogen "Create a blog post about AI"  # AutoGen compatibility mode
```

### 3. Start Local Development Server
```bash
# Run local LangGraph development server
python app/main.py
```

## 📖 Usage

### CLI Commands

#### List Workflows
```bash
python cli_runner.py list
```
Shows all available workflows organized by engine (LangGraph, AutoGen, CrewAI).

#### Run Workflows
```bash
# Basic workflow execution
python cli_runner.py <workflow_name> --goal "Your objective"

# With custom inputs
python cli_runner.py <workflow_name> --inputs '{"key": "value"}' --goal "Your objective"

# AutoGen mode
python cli_runner.py autogen "Task description" --config path/to/config.json
```

#### AutoGen Compatibility
```bash
# Simple AutoGen-style execution
python cli_runner.py autogen "Your task here"

# With specific configuration
python cli_runner.py autogen "Your task" --config config/workflows/langgraph/agent_creation/agent_creation_hitl.json

# With display options
python cli_runner.py autogen "Your task" --display minimal
```

### Workflow Configuration

Workflows are defined in JSON configuration files located in `config/workflows/`. Each workflow specifies:

```json
{
  "name": "Agent Creation with HITL",
  "description": "Interactive agent creation workflow",
  "version": "1.0",
  "engine": "langgraph",
  "nodes": [
    {
      "id": "designer_agent",
      "type": "agent_node",
      "agent": "designer_agent",
      "config": {
        "temperature": 0.7,
        "max_tokens": 2048
      }
    }
  ],
  "edges": [
    {
      "from": "designer_agent",
      "to": "coder_agent"
    }
  ]
}
```

### Agent Configuration

Agents are configured in `config/global_agents.json`:

```json
{
  "master": {
    "designer_agent": {
      "config_type": "claude"
    },
    "coder_agent": {
      "config_type": "gpt4.1"
    }
  },
  "config_types": {
    "claude": {
      "provider": "claude",
      "model": "claude-3-7-sonnet-20250219",
      "temperature": 0.7,
      "max_tokens": 4096
    }
  }
}
```

## 🏗️ Architecture

### System Overview

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   LangGraph     │    │   AutoGen       │    │   CrewAI        │
│   Workflows     │    │   Compatibility │    │   Teams         │
└─────────┬───────┘    └─────────┬───────┘    └─────────┬───────┘
          │                      │                      │
          ▼                      ▼                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                Unified Workflow Executor                       │
└─────────────────────┬───────────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Agent Registry                              │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐            │
│  │   Master    │  │  Generated  │  │   Custom    │            │
│  │   Agents    │  │   Agents    │  │   Agents    │            │
│  └─────────────┘  └─────────────┘  └─────────────┘            │
└─────────────────────┬───────────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                    BaseAgent Core                              │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐            │
│  │    Brain    │  │   Memory    │  │    LLM      │            │
│  │  (Logic)    │  │ Management  │  │ Integration │            │
│  └─────────────┘  └─────────────┘  └─────────────┘            │
└─────────────────────────────────────────────────────────────────┘
```

### Core Components

#### 1. Workflow Executor
- **Location**: `core/workflows/main/workflow_executor.py`
- **Purpose**: Pure orchestration layer that delegates to engine-specific adapters
- **Features**: Resource orchestration, streaming coordination, audit trails

#### 2. Agent System
- **Location**: `core/agents/core/infra/` + `corev2/`
- **Components**:
  - **V2 Agent Registry**: Type-safe agent registration and instantiation
  - **Unified Agent Loader**: Single loading strategy for all agent types
  - **BaseAgent**: Foundation class with lazy loading and error capture
  - **Agent Pipeline**: Post-creation pipeline for generated agents

#### 3. Framework Adapters
- **LangGraph**: Native workflow execution with graph-based routing
- **AutoGen**: Compatibility layer with familiar AutoGen patterns
- **CrewAI**: Team-based collaboration workflows

#### 4. Streaming & HITL
- **StreamingManager**: Universal streaming across all LLM providers
- **HITL Controller**: Human-in-the-loop workflow control
- **Session Management**: Persistent conversation state

### FrankenAgent Architecture

The system implements a "One BaseAgent, Multiple Frameworks" pattern:

- **Unified BaseAgent**: Single brain that powers all frameworks
- **Framework Adapters**: Thin translation layers for each framework
- **Consistent Telemetry**: Same monitoring, memory, and tooling across all frameworks
- **CrewAI Standalone**: CrewAI maintains its own architecture for now
- **Context Preparation**: Delegates to BaseAgent methods for context building

## 📁 Project Structure

```
workshop/
├── app/                          # FastAPI application
│   ├── main.py                   # FastAPI entrypoint
│   ├── assistants.py             # LangGraph assistants
│   └── hitl_graph.py            # HITL workflow definitions
├── core/                         # Core system components
│   ├── agents/                   # Agent system
│   │   ├── core/                # Core agent infrastructure
│   │   ├── generated/           # Auto-generated agents
│   │   └── master/              # Master agent definitions
│   ├── frameworks/              # Framework adapters
│   │   ├── langgraph/           # LangGraph integration
│   │   ├── autogen/             # AutoGen compatibility
│   │   └── crewai/              # CrewAI integration
│   ├── workflows/               # Workflow orchestration
│   ├── tools/                   # Utility tools and helpers
│   └── cli/                     # CLI utilities
├── config/                       # Configuration files
│   ├── workflows/               # Workflow definitions
│   │   ├── langgraph/           # LangGraph workflows
│   │   ├── autogen/             # AutoGen workflows
│   │   └── crewai/              # CrewAI workflows
│   ├── global_agents.json       # Agent configurations
│   └── engines/                 # Engine configurations
├── docs/                        # Documentation
├── tests/                       # Test suite
├── cli_runner.py               # Main CLI entry point
└── requirements.txt            # Python dependencies
```

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `OPENAI_API_KEY` | OpenAI API key | Required for OpenAI models |
| `ANTHROPIC_API_KEY` | Claude API key | Required for Claude models |
| `DEEPSEEK_API_KEY` | DeepSeek API key | Required for DeepSeek models |
| `OLLAMA_BASE_URL` | Ollama server URL | `http://localhost:11434` |
| `LOG_LEVEL` | Logging level | `INFO` |

### LLM Provider Configuration

The system supports multiple LLM providers through configuration:

```json
{
  "config_types": {
    "openai": {
      "provider": "openai",
      "model": "gpt-4o",
      "temperature": 0.7,
      "max_tokens": 4096
    },
    "claude": {
      "provider": "claude",
      "model": "claude-3-7-sonnet-20250219",
      "temperature": 0.7,
      "max_tokens": 4096
    },
    "deepseek": {
      "provider": "deepseek",
      "model": "deepseek-chat",
      "temperature": 0.1,
      "max_tokens": 2048
    }
  }
}
```

## 📚 Examples

### Agent Creation with LLMs

```python
# Create new agents using LLMs - this is the main way to build agents
python cli_runner.py agent_creation_hitl --goal "Create a blog post about AI trends"

# With custom inputs
python cli_runner.py agent_creation_hitl \
  --inputs '{"topic": "AI trends", "length": "1000 words"}' \
  --goal "Create a comprehensive blog post"
```

### Explore Workflow Examples

```python
# Use our workflows as examples to learn from and get creative
python cli_runner.py rss_final  # RSS processing and scoring
python cli_runner.py agent_creation_hitl --goal "Build a data analysis agent"
```

### AutoGen Compatibility

```python
# Simple AutoGen-style execution
python cli_runner.py autogen "Design a mobile app for task management"

# With specific configuration
python cli_runner.py autogen "Design a mobile app" \
  --config config/workflows/langgraph/agent_creation/agent_creation_hitl.json \
  --display detailed
```

### Custom Agent Creation

```python
# Create a new agent programmatically
from core.agents.core.infra.agno_base import BaseAgent

class MyCustomAgent(BaseAgent):
    async def _brain(self, ctx):
        user_text = ctx["user_text"]
        # Your custom logic here
        return {"reply": f"Hello! You said: {user_text}"}

# Register and use
agent = MyCustomAgent(name="my_agent")
response = await agent.handle_message("Hello world!")
```

### Streaming Workflow

```python
# Enable streaming for real-time output
python cli_runner.py agent_creation_hitl \
  --goal "Create a detailed analysis" \
  --stream
```

## 🧪 Testing

Run the test suite:

```bash
# Run all tests
pytest

# Run specific test categories
pytest tests/unit/          # Unit tests
pytest tests/integration/   # Integration tests
pytest tests/hitl/          # HITL tests

# Run with coverage
pytest --cov=core tests/
```

## 📊 Monitoring & Observability

The system includes comprehensive monitoring:

- **Token Tracking**: Real-time token usage and cost monitoring
- **Performance Metrics**: Latency and throughput tracking
- **Error Tracking**: Detailed error context and stack traces
- **Session Management**: Conversation state persistence
- **Audit Trails**: Complete workflow execution logs

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Commit your changes: `git commit -m 'Add amazing feature'`
4. Push to the branch: `git push origin feature/amazing-feature`
5. Open a Pull Request

### Development Setup

```bash
# Install development dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt

# Run pre-commit hooks
pre-commit install

# Run linting
ruff check .
```

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [LangGraph](https://github.com/langchain-ai/langgraph) for workflow orchestration
- [AutoGen](https://github.com/microsoft/autogen) for collaboration patterns
- [CrewAI](https://github.com/joaomdmoura/crewAI) for team-based workflows
- The AI agent community for inspiration and collaboration

## 📞 Support

- **Documentation**: See `docs/` directory for detailed documentation
- **Issues**: Report bugs and request features via GitHub Issues
- **Discussions**: Join community discussions in GitHub Discussions

---

**Use FrankenAgent to explore agentic AI! 🧬🤖**

*Built with ❤️ for the AI agent community*
