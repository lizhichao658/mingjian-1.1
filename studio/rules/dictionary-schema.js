export const CATEGORIES = [
  'absolute_term',
  'efficacy_claim',
  'data_claim',
  'heritage_claim',
  'medical_claim',
  'certification',
  'price_claim',
  'platform_restricted',
  'superstition',
  'discriminatory',
  'competitor_misuse'
]

export const RISK_LEVELS = ['high', 'medium', 'low']

const REQUIRED_STRING_FIELDS = ['id', 'category', 'categoryName', 'riskLevel', 'lawRef', 'reason', 'suggestion']

/**
 * 校验词库结构。
 * 原则：宁可拒绝加载，也不静默放行（Spec §7）。
 */
export function validateDictionary(dict) {
  const errors = []

  if (!dict || typeof dict !== 'object') {
    return { ok: false, errors: ['词库不是对象'] }
  }
  if (typeof dict.version !== 'string' || dict.version.length === 0) {
    errors.push('缺少 version')
  }
  if (typeof dict.updated !== 'string' || dict.updated.length === 0) {
    errors.push('缺少 updated')
  }
  if (!Array.isArray(dict.entries) || dict.entries.length === 0) {
    errors.push('entries 必须是非空数组')
    return { ok: false, errors }
  }

  const seen = new Set()

  dict.entries.forEach((e, i) => {
    const at = `entries[${i}]`
    if (!e || typeof e !== 'object') {
      errors.push(`${at} 不是对象`)
      return
    }

    REQUIRED_STRING_FIELDS.forEach((f) => {
      if (typeof e[f] !== 'string' || e[f].trim().length === 0) {
        errors.push(`${at}.${f} 缺失或为空`)
      }
    })

    if (typeof e.id === 'string' && e.id.length > 0) {
      if (seen.has(e.id)) {
        errors.push(`${at}.id 重复：${e.id}`)
      }
      seen.add(e.id)
    }

    if (typeof e.category === 'string' && !CATEGORIES.includes(e.category)) {
      errors.push(`${at}.category 未知：${e.category}`)
    }

    if (typeof e.riskLevel === 'string' && !RISK_LEVELS.includes(e.riskLevel)) {
      errors.push(`${at}.riskLevel 未知：${e.riskLevel}`)
    }

    if (!Array.isArray(e.patterns) || e.patterns.length === 0) {
      errors.push(`${at}.patterns 必须是非空数组`)
    } else if (!e.patterns.every((x) => typeof x === 'string' && x.length > 0)) {
      errors.push(`${at}.patterns 含非字符串或空串`)
    }

    const mode = e.matchMode === undefined ? 'substring' : e.matchMode
    if (mode !== 'substring' && mode !== 'regex') {
      errors.push(`${at}.matchMode 未知：${e.matchMode}`)
    }
    if (mode === 'regex' && Array.isArray(e.patterns)) {
      e.patterns.forEach((pt) => {
        try {
          new RegExp(pt)
        } catch (err) {
          errors.push(`${at} 正则无法编译：${pt}`)
        }
      })
    }

    if (e.riskLevel === 'medium' && e.needManualCheck !== true) {
      errors.push(`${at} medium 风险词条必须 needManualCheck: true`)
    }
  })

  return { ok: errors.length === 0, errors }
}
