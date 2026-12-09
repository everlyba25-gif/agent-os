/**
 * Determines whether an agent persona is technical (e.g. developer, devops, QA, coder, system architect)
 * versus creative / business / non-technical (e.g. book-writer, copywriter, marketing, sales, HR).
 *
 * Technical agents receive code execution tools and sandbox takeover controls in their workspace,
 * whereas non-technical agents have their UI streamlined to reduce cognitive load.
 */
export function isTechnicalAgent(agentName?: string | null, profile?: any): boolean {
  const name = (agentName || '').toLowerCase().trim();
  if (!name) return false;

  // Technical keywords in name / identifier
  const techKeywords = [
    'dev',
    'code',
    'engineer',
    'coder',
    'qa',
    'test',
    'architect',
    'sys',
    'admin',
    'devops',
    'infra',
    'terminal',
    'bash',
    'backend',
    'frontend',
    'fullstack',
    'debugger',
    'sre'
  ];

  if (techKeywords.some((k) => name.includes(k))) {
    return true;
  }

  // Check profile metadata if provided
  if (profile) {
    const role = (profile.role_title || profile.role || '').toLowerCase();
    const dept = (profile.department || '').toLowerCase();

    const techDepts = ['engineering', 'qa', 'devops', 'infra', 'technology', 'tech', 'quality'];
    if (techDepts.some((d) => dept.includes(d))) {
      return true;
    }

    const techRoles = ['engineer', 'developer', 'coder', 'architect', 'tester', 'security', 'devops', 'sre'];
    if (techRoles.some((r) => role.includes(r))) {
      return true;
    }

    if (Array.isArray(profile.allowed_tools)) {
      const techTools = ['sandbox', 'terminal', 'bash', 'run_command', 'execute_code', 'write_file', 'edit_file'];
      if (profile.allowed_tools.some((t: string) => techTools.includes(t.toLowerCase()))) {
        return true;
      }
    }
  }

  return false;
}

