import { validateDictionary } from './dictionary-schema.js'

const RISK_WEIGHT = { high: 3, medium: 2, low: 1 }

/**
 * 从词库条目中找出所有命中区间。
 * start/end 均为 JavaScript UTF-16 代码单元索引，供 slice 与高亮共用。
 * 返回候选数组，尚未去重。
 */
function findMatches(text, entry) {
  const mode = entry.matchMode === undefined ? 'substring' : entry.matchMode
  const hits = []

  if (mode === 'substring') {
    entry.patterns.forEach((p) => {
      let from = 0
      while (true) {
        const at = text.indexOf(p, from)
        if (at === -1) break
        hits.push({ start: at, end: at + p.length, matchedText: text.slice(at, at + p.length), entry })
        from = at + 1
      }
    })
  } else {
    entry.patterns.forEach((p) => {
      const re = new RegExp(p, 'g')
      let m
      while ((m = re.exec(text)) !== null) {
        if (m[0].length === 0) {
          re.lastIndex += 1
          continue
        }
        hits.push({ start: m.index, end: m.index + m[0].length, matchedText: m[0], entry })
      }
    })
  }
  return hits
}

/**
 * 去重规则：区间完全相同时，保留风险更高者；风险相同则保留 id 字典序更小者。
 * 区间不同但重叠时，保留更长的区间。
 */
function dedupe(hits) {
  const sorted = [...hits].sort((a, b) => {
    if (a.start !== b.start) return a.start - b.start
    return b.end - a.end
  })

  const kept = []
  sorted.forEach((h) => {
    const last = kept[kept.length - 1]
    if (!last) {
      kept.push(h)
      return
    }

    if (h.start === last.start && h.end === last.end) {
      const hw = RISK_WEIGHT[h.entry.riskLevel] || 0
      const lw = RISK_WEIGHT[last.entry.riskLevel] || 0
      if (hw > lw) {
        kept[kept.length - 1] = h
      } else if (hw === lw && h.entry.id < last.entry.id) {
        kept[kept.length - 1] = h
      }
      return
    }

    // 与上一条重叠：保留更长者
    if (h.start < last.end) {
      if (h.end - h.start > last.end - last.start) {
        kept[kept.length - 1] = h
      }
      return
    }

    kept.push(h)
  })

  return kept
}

export function createEngine(dictionary) {
  const check = validateDictionary(dictionary)
  if (!check.ok) {
    throw new Error('词库校验未通过：' + check.errors.join('; '))
  }

  const entries = dictionary.entries

  function analyze(text, options = {}) {
    const scene = options.scene
    const source = typeof text === 'string' ? text : ''
    const empty = {
      ok: true,
      dictionaryVersion: dictionary.version,
      isMarketingContent: false,
      violations: [],
      summary: { total: 0, high: 0, medium: 0, low: 0 }
    }
    if (source.length === 0) return empty

    const applicable = entries.filter((e) => {
      if (!Array.isArray(e.scenes) || e.scenes.length === 0) return true
      return scene !== undefined && e.scenes.includes(scene)
    })

    const hits = []
    applicable.forEach((e) => hits.push(...findMatches(source, e)))

    const violations = dedupe(hits).map((h) => ({
      entryId: h.entry.id,
      violationId: `${h.entry.id}@${h.start}-${h.end}`,
      matchedText: h.matchedText,
      start: h.start,
      end: h.end,
      category: h.entry.category,
      categoryName: h.entry.categoryName,
      riskLevel: h.entry.riskLevel,
      lawRef: h.entry.lawRef,
      reason: h.entry.reason,
      suggestion: h.entry.suggestion,
      // 短词可能脱离语境误命中；高风险短词也强制转人工确认，不自动下结论。
      needManualCheck: h.entry.needManualCheck === true
        || (h.entry.riskLevel === 'high' && h.matchedText.length <= 2)
    }))

    const summary = { total: violations.length, high: 0, medium: 0, low: 0 }
    violations.forEach((v) => {
      if (summary[v.riskLevel] !== undefined) summary[v.riskLevel] += 1
    })

    return {
      ok: true,
      dictionaryVersion: dictionary.version,
      isMarketingContent: detectMarketing(source, violations),
      violations,
      summary
    }
  }

  return { version: dictionary.version, analyze }
}

/**
 * 营销文本启发式判定（Task 4 会补测试）。
 * 命中任一违规词即视为营销文本；否则按营销信号词判断。
 */
const MARKETING_SIGNALS = [
  '元', '￥', '¥', '折', '优惠', '促销', '限时', '抢购', '购买', '下单', '包邮',
  '咨询', '加盟', '合作', '电话', '联系', '预约', '免费', '新品', '上市', '品牌'
]

export function detectMarketing(text, violations) {
  if (violations && violations.length > 0) return true
  return MARKETING_SIGNALS.some((s) => text.includes(s))
}


/** 输入长度上限：超长不静默截断，由调用方提示分段（Spec §7） */
export const MAX_INPUT_LENGTH = 3000
