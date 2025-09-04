# Effects System Usage Guide

## Overview

The Effects System replaces postprocess routing with config-driven parallel execution. Business nodes declare effects, and the system automatically injects tee nodes for `Send()` operations.

## How It Works

1. **Declare** effects in node config
2. **Automatic** tee node injection at build-time  
3. **Parallel** execution via native LangGraph Send()

## Basic Configuration

### Simple Effect
```json
{
  "name": "process_order",
  "effects": [
    {
      "to": "notify_ops",
      "payload": {"order_id": "{{order_id}}", "status": "completed"}
    }
  ]
}
```

### Multiple Effects (Parallel)
```json
{
  "name": "order_completed",
  "effects": [
    {
      "to": "inventory_update",
      "payload": {"product_id": "{{product_id}}", "quantity": "{{quantity}}"}
    },
    {
      "to": "customer_notification", 
      "payload": {"order_id": "{{order_id}}", "status": "completed"}
    }
  ]
}
```

### Conditional Effects
```json
{
  "name": "data_processor",
  "effects": [
    {
      "to": "success_log",
      "payload": {"status": "completed"}
    }
  ],
  "config": {
    "conditional_effects": {
      "when": "state.error_count > 0",
      "effects": [
        {
          "to": "error_handler",
          "payload": {"errors": "{{state.errors}}"}
        }
      ]
    }
  }
}
```

## Migration from Postprocess

### Old Postprocess
```json
{
  "name": "process_data",
  "postprocess": {
    "always": ["notify_success", "log_completion"],
    "when": [
      {
        "to": "notify_error",
        "if": "state.has_errors"
      }
    ]
  }
}
```

### New Effects
```json
{
  "name": "process_data",
  "effects": [
    {
      "to": "notify_success",
      "payload": {"status": "completed"}
    },
    {
      "to": "log_completion",
      "payload": {"timestamp": "{{timestamp}}"}
    }
  ],
  "config": {
    "conditional_effects": {
      "when": "state.has_errors",
      "effects": [
        {
          "to": "notify_error",
          "payload": {"errors": "{{state.errors}}"}
        }
      ]
    }
  }
}
```

## Payload Templates

### State Variable Interpolation
Use `{{variable_name}}` syntax to reference state values:

```json
{
  "effects": [
    {
      "to": "slack_notification",
      "payload": {
        "channel": "#{{channel_name}}",
        "message": "Process completed for {{user_name}}",
        "metadata": {
          "user_id": "{{user_id}}",
          "timestamp": "{{timestamp}}"
        }
      }
    }
  ]
}
```

## Edge Handling

### Automatic Rewiring
The system automatically handles edge rewiring:

**Before:** `node_a → node_b → node_c`
**After:** `node_a → __tee__node_a → node_b → node_c`

### No Manual Edge Configuration
```json
// ❌ Don't do this
"edges": [
  { "from": "process_order", "to": "notify_ops" }
]

// ✅ Effects handle routing automatically
"effects": [
  { "to": "notify_ops", "payload": {...} }
]
```

## Best Practices

### 1. Keep Effects Simple
```json
// ✅ Good: Simple, focused effects
"effects": [
  {
    "to": "notification_service",
    "payload": {"message": "{{status_message}}"}
  }
]

// ❌ Avoid: Complex business logic
"effects": [
  {
    "to": "complex_processor",
    "payload": {
      "business_logic": "{{complex_calculation}}"
    }
  }
]
```

### 2. Use Descriptive Target Names
```json
// ✅ Good: Clear names
"effects": [
  { "to": "slack_daily_news", "payload": {...} },
  { "to": "metrics_tracker", "payload": {...} }
]

// ❌ Avoid: Generic names
"effects": [
  { "to": "notify", "payload": {...} }
]
```

### 3. Structure Payloads Consistently
```json
"effects": [
  {
    "to": "service_a",
    "payload": {
      "event_type": "{{event_type}}",
      "entity_id": "{{entity_id}}",
      "timestamp": "{{timestamp}}"
    }
  }
]
```

## Troubleshooting

### Common Issues

**Effects Not Executing:**
- Check target nodes exist in workflow
- Verify payload syntax is valid JSON
- Ensure no circular dependencies

**Payload Variables Not Interpolating:**
- Confirm state variables exist
- Check variable naming matches state fields
- Verify syntax: `{{variable_name}}`

**Tee Nodes Not Created:**
- Ensure `effects` field is at node level
- Check effects array is not empty
- Verify workflow uses new graph builder

### Debug Information
```
🔧 Effects injection completed
🔧 Injected 2 tee nodes for effects
🔧 Added conditional edge from entry_node
```

## Key Benefits

- ✅ **No Runtime Overhead**: Effects compiled at build-time
- ✅ **Clean Business Logic**: Nodes focus on business logic, not routing
- ✅ **Parallel Execution**: Native LangGraph Send() support
- ✅ **Config-Driven**: Easy to modify without code changes
- ✅ **Type Safe**: Maintains existing FlowPolicy structure

## Summary

The Effects System provides clean, declarative parallel execution without runtime routing complexity. By migrating from postprocess to effects, you get better performance, cleaner code, and more predictable execution patterns.
