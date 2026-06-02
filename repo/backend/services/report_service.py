import os
import json
from datetime import datetime
from typing import Dict, Any, List
from jinja2 import Template


class ReportService:
    def __init__(self):
        self.report_template = """# {{ title }}

**生成时间:** {{ generated_at }}
**直播主题:** {{ live_topic }}
**直播时长:** {{ duration }} 分钟

---

## 一、直播概览

### 核心数据指标
| 指标 | 数值 |
|------|------|
| 总观看人数 | {{ summary.key_metrics.total_viewers if summary.key_metrics else '-' }} |
| 峰值在线 | {{ summary.key_metrics.peak_online if summary.key_metrics else '-' }} |
| 总订单量 | {{ summary.key_metrics.total_orders if summary.key_metrics else '-' }} |
| 转化率 | {{ summary.key_metrics.conversion_rate if summary.key_metrics else '-' }}% |
| 客单价 | ¥{{ summary.key_metrics.avg_order_value if summary.key_metrics else '-' }} |
| GMV | ¥{{ '{:,.0f}'.format(summary.key_metrics.gmv) if summary.key_metrics else '-' }} |

### 整体总结
{{ summary.summary if summary.summary else '暂无总结' }}

---

## 二、直播亮点

{% for highlight in summary.highlights %}
- {{ highlight }}
{% endfor %}

---

## 三、高转化话术分析

### TOP 高转化话术
{% for script in conversion_analysis.high_conversion_scripts %}
#### {{ loop.index }}. [{{ script.timestamp }}] {{ script.speaker }}

> {{ script.content }}

- **转化率:** {{ script.conversion_rate }}%
- **订单增长:** +{{ script.order_surge }} 单
- **分析:** {{ script.analysis }}

{% endfor %}

### 低转化话术警示
{% for script in conversion_analysis.low_conversion_scripts %}
#### {{ loop.index }}. [{{ script.timestamp }}] {{ script.speaker }}

> {{ script.content }}

- **转化率:** {{ script.conversion_rate }}%
- **订单下降:** -{{ script.order_drop }} 单
- **分析:** {{ script.analysis }}

{% endfor %}

### 关键转化策略
{% for tactic in conversion_analysis.key_tactics %}
- {{ tactic }}
{% endfor %}

---

## 四、脚本优化建议

### 结构优化
{% for item in optimization_suggestions.structure_optimization %}
#### 问题
{{ item.issue }}

#### 建议
{{ item.suggestion }}

{% endfor %}

### 话术优化
{% for item in optimization_suggestions.script_optimization %}
#### 原文
> {{ item.original }}

#### 优化后
> {{ item.optimized }}

#### 优化理由
{{ item.reason }}

{% endfor %}

### 互动优化建议
{% for suggestion in optimization_suggestions.interaction_optimization %}
- {{ suggestion }}
{% endfor %}

### 整体建议
{{ optimization_suggestions.overall_recommendation if optimization_suggestions.overall_recommendation else '暂无' }}

---

## 五、存在问题

{% for problem in summary.problems %}
- {{ problem }}
{% endfor %}

---

## 六、完整话术记录

{% for segment in transcript_segments %}
### [{{ format_timestamp(segment.start) }} - {{ format_timestamp(segment.end) }}] {{ segment.speaker if segment.speaker else '未知' }}

{{ segment.text }}

{% endfor %}

---

*本报告由直播复盘系统自动生成*
"""

    def format_timestamp(self, seconds: float) -> str:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{secs:02d}"
        return f"{minutes:02d}:{secs:02d}"

    def generate_markdown_report(
        self,
        live_topic: str,
        transcript_segments: List[Dict[str, Any]],
        summary: Dict[str, Any],
        conversion_analysis: Dict[str, Any],
        optimization_suggestions: Dict[str, Any],
        duration: int = 120
    ) -> str:
        template = Template(self.report_template)
        generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        markdown_content = template.render(
            title=f"直播复盘报告 - {live_topic}",
            generated_at=generated_at,
            live_topic=live_topic,
            duration=duration,
            summary=summary,
            conversion_analysis=conversion_analysis,
            optimization_suggestions=optimization_suggestions,
            transcript_segments=transcript_segments,
            format_timestamp=self.format_timestamp
        )

        return markdown_content

    def save_report(self, markdown_content: str, output_dir: str, filename: str = None) -> str:
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"live_review_report_{timestamp}.md"

        filepath = os.path.join(output_dir, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(markdown_content)

        return filepath

    def generate_json_report(
        self,
        live_topic: str,
        transcript_segments: List[Dict[str, Any]],
        summary: Dict[str, Any],
        conversion_analysis: Dict[str, Any],
        optimization_suggestions: Dict[str, Any]
    ) -> Dict[str, Any]:
        return {
            "live_topic": live_topic,
            "generated_at": datetime.now().isoformat(),
            "transcript_segments": transcript_segments,
            "summary": summary,
            "conversion_analysis": conversion_analysis,
            "optimization_suggestions": optimization_suggestions
        }

    def save_json_report(self, report_data: Dict[str, Any], output_dir: str, filename: str = None) -> str:
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"live_review_report_{timestamp}.json"

        filepath = os.path.join(output_dir, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, ensure_ascii=False, indent=2)

        return filepath
