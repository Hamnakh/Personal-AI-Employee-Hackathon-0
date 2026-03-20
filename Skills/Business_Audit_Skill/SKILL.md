# Business Audit Skill

## Purpose
Conduct comprehensive business audits across operations, finances, compliance, and performance metrics. This skill analyzes business data, processes, and outcomes to identify strengths, weaknesses, risks, and opportunities, providing actionable recommendations for improvement and strategic decision-making.

## Input
- **audit_type**: financial|operational|compliance|performance|security|comprehensive (required)
- **scope**: Departments, processes, or systems to audit (required)
- **period**: Time period for audit analysis (required)
- **business_context**: Industry, company size, business model (optional)
- **objectives**: Specific audit objectives or questions to answer (optional)
- **data_sources**: Available data sources and systems (optional)
- **compliance_frameworks**: Relevant compliance frameworks (SOC2, ISO27001, GDPR, HIPAA) (optional)
- **benchmark_data**: Industry benchmarks for comparison (optional)
- **previous_audits**: Results from previous audits for trend analysis (optional)
- **stakeholders**: Key stakeholders and their concerns (optional)
- **risk_tolerance**: low|medium|high (optional, default: medium)
- **detail_level**: executive|detailed|comprehensive (optional, default: detailed)

## Output
```json
{
  "audit_report": {
    "report_id": "unique audit identifier",
    "generated_at": "ISO8601 timestamp",
    "audit_info": {
      "type": "audit type",
      "scope": "audit scope",
      "period": {"start": "ISO8601", "end": "ISO8601"},
      "auditor": "audit entity",
      "methodology": "audit methodology used"
    },
    "executive_summary": {
      "overall_rating": "excellent|good|fair|poor|critical",
      "overall_score": 0-100,
      "key_findings": ["Finding 1", "Finding 2"],
      "critical_issues": ["Issue 1", "Issue 2"],
      "top_recommendations": ["Recommendation 1", "Recommendation 2"],
      "summary_narrative": "2-3 paragraph executive summary"
    },
    "audit_areas": [
      {
        "area_id": "A1",
        "area_name": "Audit area name",
        "category": "category",
        "rating": "excellent|good|fair|poor|critical",
        "score": 0-100,
        "weight": 0.0-1.0,
        "findings": [
          {
            "finding_id": "F1.1",
            "title": "Finding title",
            "type": "strength|weakness|risk|opportunity|observation",
            "severity": "critical|high|medium|low|info",
            "description": "Detailed finding description",
            "evidence": ["Evidence 1", "Evidence 2"],
            "impact": "Business impact description",
            "root_cause": "Underlying cause",
            "recommendation": "Recommended action",
            "priority": "critical|high|medium|low",
            "effort": "low|medium|high",
            "estimated_cost": {"min": number, "max": number, "currency": "USD"},
            "roi": "Expected return on investment",
            "timeline": "Recommended implementation timeline",
            "owner": "Recommended owner role",
            "status": "open|in_progress|resolved"
          }
        ],
        "metrics": [
          {
            "metric": "Metric name",
            "current_value": "Current value",
            "benchmark": "Benchmark value",
            "variance": "+/- X%",
            "trend": "improving|stable|declining",
            "status": "on_target|at_risk|off_target"
          }
        ],
        "controls_assessment": [
          {
            "control": "Control name",
            "type": "preventive|detective|corrective",
            "effectiveness": "effective|partially_effective|ineffective",
            "gaps": ["Gap 1", "Gap 2"]
          }
        ]
      }
    ],
    "risk_assessment": {
      "overall_risk_level": "low|medium|high|critical",
      "risk_matrix": [
        {
          "risk_id": "R1",
          "risk_name": "Risk name",
          "category": "risk category",
          "probability": "low|medium|high",
          "impact": "low|medium|high",
          "risk_score": 1-9,
          "description": "Risk description",
          "mitigation_status": "none|partial|adequate",
          "mitigation_recommendations": ["Recommendation 1"]
        }
      ],
      "emerging_risks": ["Emerging risk 1", "Emerging risk 2"]
    },
    "compliance_status": {
      "frameworks_assessed": ["SOC2", "GDPR"],
      "overall_compliance": "compliant|partially_compliant|non_compliant",
      "compliance_by_framework": [
        {
          "framework": "Framework name",
          "compliance_percentage": 0-100,
          "controls_met": number,
          "controls_total": number,
          "gaps": ["Gap 1", "Gap 2"],
          "remediation_priority": "critical|high|medium|low"
        }
      ]
    },
    "financial_analysis": {
      "key_metrics": {},
      "trend_analysis": {},
      "variance_analysis": {},
      "anomalies_detected": []
    },
    "performance_analysis": {
      "kpis_assessed": [],
      "goal_attainment": {},
      "efficiency_metrics": {},
      "productivity_analysis": {}
    },
    "recommendations_summary": {
      "immediate_actions": [
        {
          "action": "Action description",
          "reason": "Why it's urgent",
          "deadline": "Recommended deadline",
          "owner": "Recommended owner"
        }
      ],
      "short_term": [],
      "long_term": [],
      "investment_required": {"min": number, "max": number, "currency": "USD"},
      "expected_benefits": {}
    },
    "trend_analysis": {
      "improving_areas": ["Area 1", "Area 2"],
      "declining_areas": ["Area 1", "Area 2"],
      "stable_areas": ["Area 1", "Area 2"],
      "comparison_to_previous": "Summary of changes since last audit"
    },
    "appendix": {
      "methodology_details": "Detailed methodology description",
      "data_sources": ["Source 1", "Source 2"],
      "limitations": ["Limitation 1", "Limitation 2"],
      "glossary": {},
      "references": []
    }
  },
  "action_plan": {
    "phase_1_immediate": {
      "timeline": "0-30 days",
      "actions": [],
      "resources_required": {}
    },
    "phase_2_short_term": {
      "timeline": "30-90 days",
      "actions": [],
      "resources_required": {}
    },
    "phase_3_long_term": {
      "timeline": "90+ days",
      "actions": [],
      "resources_required": {}
    }
  }
}
```

## Step by Step Reasoning

1. **Audit Planning & Scoping**
   - Define audit boundaries and objectives
   - Identify stakeholders and their requirements
   - Determine audit methodology and framework
   - Establish evaluation criteria and benchmarks

2. **Data Collection & Validation**
   - Gather data from specified sources
   - Validate data completeness and accuracy
   - Normalize data for analysis
   - Document data limitations

3. **Area-by-Area Analysis**
   - Evaluate each audit area against criteria
   - Collect evidence for findings
   - Calculate metrics and compare to benchmarks
   - Assess control effectiveness

4. **Finding Identification**
   - Identify strengths (what's working well)
   - Identify weaknesses (what needs improvement)
   - Identify risks (potential future problems)
   - Identify opportunities (areas for enhancement)

5. **Finding Evaluation**
   - Assess severity based on impact and likelihood
   - Determine root causes
   - Calculate potential business impact
   - Prioritize based on urgency and importance

6. **Risk Assessment**
   - Identify risks across all audit areas
   - Evaluate probability and impact
   - Calculate risk scores
   - Map risks to mitigation strategies

7. **Compliance Evaluation**
   - Map controls to compliance requirements
   - Assess control effectiveness
   - Identify compliance gaps
   - Calculate compliance percentages

8. **Financial Analysis**
   - Analyze financial metrics and trends
   - Identify variances from plan/budget
   - Detect anomalies and outliers
   - Assess financial health indicators

9. **Performance Analysis**
   - Evaluate KPI performance
   - Assess goal attainment
   - Analyze efficiency and productivity
   - Identify performance drivers

10. **Recommendation Development**
    - Develop actionable recommendations for each finding
    - Estimate effort, cost, and timeline
    - Calculate expected ROI
    - Prioritize recommendations

11. **Action Plan Creation**
    - Group recommendations into phases
    - Define resource requirements
    - Establish timelines and milestones
    - Assign ownership

12. **Report Synthesis**
    - Create executive summary
    - Compile detailed findings
    - Generate overall ratings
    - Prepare presentation-ready output

## Failure Handling

| Failure Scenario | Recovery Action |
|-----------------|-----------------|
| Data sources unavailable | Document limitation, proceed with available data, flag affected areas |
| Incomplete data for audit area | Note data gaps, provide qualitative assessment, recommend data collection |
| Benchmark data unavailable | Use industry averages, note limitation, recommend establishing internal baselines |
| Previous audit data unavailable | Conduct standalone audit, note inability to show trends |
| Scope too broad for available data | Focus on areas with sufficient data, recommend scope adjustment |
| Compliance framework not recognized | Use generic compliance assessment, note framework not in knowledge base |
| Conflicting data from sources | Present range, note discrepancy, recommend data reconciliation |
| Stakeholder input unavailable | Proceed with objective analysis, note stakeholder perspectives not incorporated |
| Audit period insufficient for trends | Note limitation, provide point-in-time assessment |
| Risk tolerance not specified | Use medium risk tolerance, note assumption |

## Example Usage

### Example 1: Comprehensive Security Audit
**Input:**
```json
{
  "audit_type": "comprehensive",
  "scope": ["information_security", "access_controls", "data_protection", "incident_response"],
  "period": {"start": "2025-10-01T00:00:00Z", "end": "2026-03-05T23:59:59Z"},
  "business_context": {
    "industry": "SaaS Technology",
    "company_size": "150 employees",
    "business_model": "B2B Enterprise Software"
  },
  "compliance_frameworks": ["SOC2", "ISO27001", "GDPR"],
  "risk_tolerance": "low",
  "detail_level": "detailed"
}
```

**Output:**
```json
{
  "audit_report": {
    "report_id": "audit_sec_2026_q1_001",
    "generated_at": "2026-03-05T12:00:00Z",
    "audit_info": {
      "type": "comprehensive",
      "scope": "Information Security, Access Controls, Data Protection, Incident Response",
      "period": {"start": "2025-10-01T00:00:00Z", "end": "2026-03-05T23:59:59Z"},
      "auditor": "Automated Business Audit System",
      "methodology": "Risk-based audit approach aligned with SOC2 Trust Services Criteria and ISO27001 controls"
    },
    "executive_summary": {
      "overall_rating": "good",
      "overall_score": 78,
      "key_findings": [
        "Strong access control framework with MFA enforcement at 95%",
        "Incident response plan documented but not tested in 12 months",
        "Data encryption comprehensive but key rotation overdue",
        "Security awareness training completion at 87% (below 95% target)"
      ],
      "critical_issues": [
        "Privileged access reviews not conducted for 6 months",
        "Third-party vendor security assessments incomplete for 40% of vendors"
      ],
      "top_recommendations": [
        "Implement quarterly privileged access reviews",
        "Complete vendor security assessments within 60 days",
        "Conduct incident response tabletop exercise",
        "Achieve 95% security training completion"
      ],
      "summary_narrative": "The organization demonstrates a mature security posture with strong foundational controls in place. Access management and encryption implementations are commendable. However, several operational security practices require attention, particularly around access reviews and vendor management.\n\nThe overall risk level is moderate, with no critical vulnerabilities identified in technical controls. The primary gaps are in operational consistency and documentation. With focused effort on the recommended actions, the organization can achieve strong compliance readiness within 90 days."
    },
    "audit_areas": [
      {
        "area_id": "A1",
        "area_name": "Access Controls",
        "category": "information_security",
        "rating": "good",
        "score": 82,
        "weight": 0.30,
        "findings": [
          {
            "finding_id": "F1.1",
            "title": "MFA Enforcement Strong",
            "type": "strength",
            "severity": "info",
            "description": "Multi-factor authentication is enforced for 95% of user accounts across all systems.",
            "evidence": ["IAM system reports 95% MFA enrollment", "Only 5% service accounts exempted with documented justification"],
            "impact": "Significantly reduces risk of credential-based attacks",
            "root_cause": "Strong security policy and enforcement",
            "recommendation": "Continue monitoring and work toward 100% by addressing remaining service accounts",
            "priority": "low",
            "effort": "low",
            "timeline": "Ongoing",
            "owner": "Security Team",
            "status": "open"
          },
          {
            "finding_id": "F1.2",
            "title": "Privileged Access Reviews Overdue",
            "type": "weakness",
            "severity": "high",
            "description": "Quarterly privileged access reviews have not been conducted for the past 6 months. 47 privileged accounts have not been reviewed since Q3 2025.",
            "evidence": ["Access review logs show last review completed Q3 2025", "47 privileged accounts without current review"],
            "impact": "Increased risk of excessive privileges and potential unauthorized access",
            "root_cause": "Resource constraints and lack of automated review process",
            "recommendation": "Conduct immediate privileged access review and implement automated quarterly review process",
            "priority": "critical",
            "effort": "medium",
            "estimated_cost": {"min": 5000, "max": 10000, "currency": "USD"},
            "roi": "Reduced breach risk; compliance requirement",
            "timeline": "Complete review within 30 days",
            "owner": "Security Manager",
            "status": "open"
          }
        ],
        "metrics": [
          {
            "metric": "MFA Enrollment Rate",
            "current_value": "95%",
            "benchmark": "95%",
            "variance": "0%",
            "trend": "stable",
            "status": "on_target"
          },
          {
            "metric": "Access Review Completion",
            "current_value": "53%",
            "benchmark": "100%",
            "variance": "-47%",
            "trend": "declining",
            "status": "off_target"
          },
          {
            "metric": "Privileged Account Ratio",
            "current_value": "8.5%",
            "benchmark": "<10%",
            "variance": "+1.5%",
            "trend": "stable",
            "status": "on_target"
          }
        ],
        "controls_assessment": [
          {
            "control": "Multi-Factor Authentication",
            "type": "preventive",
            "effectiveness": "effective",
            "gaps": []
          },
          {
            "control": "Access Review Process",
            "type": "detective",
            "effectiveness": "partially_effective",
            "gaps": ["Not executed on schedule", "No automation"]
          }
        ]
      },
      {
        "area_id": "A2",
        "area_name": "Data Protection",
        "category": "data_protection",
        "rating": "good",
        "score": 85,
        "weight": 0.25,
        "findings": [
          {
            "finding_id": "F2.1",
            "title": "Encryption Key Rotation Overdue",
            "type": "risk",
            "severity": "medium",
            "description": "Encryption keys for data-at-rest have not been rotated in 18 months. Policy requires annual rotation.",
            "evidence": ["Key management logs show last rotation August 2024", "Policy DOC-SEC-003 requires 12-month rotation"],
            "impact": "Increased risk if keys have been compromised; compliance gap",
            "root_cause": "Key rotation process requires manual intervention; no automated scheduling",
            "recommendation": "Implement automated key rotation and execute immediate rotation",
            "priority": "high",
            "effort": "medium",
            "estimated_cost": {"min": 10000, "max": 20000, "currency": "USD"},
            "roi": "Compliance adherence; reduced cryptographic risk",
            "timeline": "60 days",
            "owner": "Security Engineering",
            "status": "open"
          }
        ],
        "metrics": [
          {
            "metric": "Data Encryption Coverage",
            "current_value": "100%",
            "benchmark": "100%",
            "variance": "0%",
            "trend": "stable",
            "status": "on_target"
          },
          {
            "metric": "Key Rotation Compliance",
            "current_value": "0%",
            "benchmark": "100%",
            "variance": "-100%",
            "trend": "declining",
            "status": "off_target"
          }
        ],
        "controls_assessment": [
          {
            "control": "Data Encryption",
            "type": "preventive",
            "effectiveness": "effective",
            "gaps": []
          },
          {
            "control": "Key Management",
            "type": "preventive",
            "effectiveness": "partially_effective",
            "gaps": ["Rotation not automated", "No alerting for overdue rotation"]
          }
        ]
      },
      {
        "area_id": "A3",
        "area_name": "Incident Response",
        "category": "incident_response",
        "rating": "fair",
        "score": 65,
        "weight": 0.25,
        "findings": [
          {
            "finding_id": "F3.1",
            "title": "Incident Response Plan Not Tested",
            "type": "weakness",
            "severity": "high",
            "description": "The incident response plan has not been tested via tabletop exercise or simulation in over 12 months.",
            "evidence": ["IR plan document dated January 2025", "No exercise records in past 12 months", "Policy requires annual testing"],
            "impact": "Team may not be prepared to respond effectively to actual incidents",
            "root_cause": "Competing priorities; lack of dedicated exercise facilitator",
            "recommendation": "Schedule and conduct tabletop exercise within 60 days; establish annual exercise calendar",
            "priority": "high",
            "effort": "medium",
            "estimated_cost": {"min": 5000, "max": 15000, "currency": "USD"},
            "roi": "Improved incident response capability; reduced incident impact",
            "timeline": "60 days",
            "owner": "Security Manager",
            "status": "open"
          }
        ],
        "metrics": [
          {
            "metric": "IR Plan Testing Frequency",
            "current_value": "18 months",
            "benchmark": "12 months",
            "variance": "+6 months",
            "trend": "declining",
            "status": "off_target"
          },
          {
            "metric": "Mean Time to Detect (MTTD)",
            "current_value": "4.2 hours",
            "benchmark": "<4 hours",
            "variance": "+5%",
            "trend": "improving",
            "status": "at_risk"
          },
          {
            "metric": "Mean Time to Respond (MTTR)",
            "current_value": "8.5 hours",
            "benchmark": "<8 hours",
            "variance": "+6%",
            "trend": "stable",
            "status": "at_risk"
          }
        ],
        "controls_assessment": [
          {
            "control": "Incident Response Plan",
            "type": "corrective",
            "effectiveness": "partially_effective",
            "gaps": ["Not tested", "Contact list may be outdated"]
          }
        ]
      },
      {
        "area_id": "A4",
        "area_name": "Security Awareness",
        "category": "information_security",
        "rating": "fair",
        "score": 72,
        "weight": 0.20,
        "findings": [
          {
            "finding_id": "F4.1",
            "title": "Training Completion Below Target",
            "type": "weakness",
            "severity": "medium",
            "description": "Security awareness training completion rate is 87%, below the 95% organizational target.",
            "evidence": ["LMS reports 131/150 employees completed", "19 employees overdue by 30+ days"],
            "impact": "Increased risk of security incidents due to human error",
            "root_cause": "Insufficient follow-up; new hires not completing within 30 days",
            "recommendation": "Implement manager escalation for overdue training; add training to onboarding checklist",
            "priority": "medium",
            "effort": "low",
            "estimated_cost": {"min": 0, "max": 2000, "currency": "USD"},
            "roi": "Reduced human risk factor; compliance adherence",
            "timeline": "30 days",
            "owner": "HR / Security",
            "status": "open"
          }
        ],
        "metrics": [
          {
            "metric": "Training Completion Rate",
            "current_value": "87%",
            "benchmark": "95%",
            "variance": "-8%",
            "trend": "stable",
            "status": "off_target"
          },
          {
            "metric": "Phishing Test Failure Rate",
            "current_value": "12%",
            "benchmark": "<10%",
            "variance": "+2%",
            "trend": "improving",
            "status": "at_risk"
          }
        ],
        "controls_assessment": [
          {
            "control": "Security Awareness Training",
            "type": "preventive",
            "effectiveness": "partially_effective",
            "gaps": ["Incomplete enrollment", "No enforcement mechanism"]
          }
        ]
      }
    ],
    "risk_assessment": {
      "overall_risk_level": "medium",
      "risk_matrix": [
        {
          "risk_id": "R1",
          "risk_name": "Unauthorized Access via Excessive Privileges",
          "category": "access_control",
          "probability": "medium",
          "impact": "high",
          "risk_score": 6,
          "description": "Lack of regular privileged access reviews increases risk of excessive permissions and potential unauthorized access",
          "mitigation_status": "partial",
          "mitigation_recommendations": ["Implement quarterly access reviews", "Automate access certification process"]
        },
        {
          "risk_id": "R2",
          "risk_name": "Vendor Security Breach Impact",
          "category": "third_party",
          "probability": "medium",
          "impact": "high",
          "risk_score": 6,
          "description": "Incomplete vendor security assessments mean potential vulnerabilities in third-party integrations",
          "mitigation_status": "partial",
          "mitigation_recommendations": ["Complete pending assessments", "Implement vendor risk scoring"]
        },
        {
          "risk_id": "R3",
          "risk_name": "Ineffective Incident Response",
          "category": "incident_response",
          "probability": "low",
          "impact": "critical",
          "risk_score": 4,
          "description": "Untested IR plan may result in delayed or ineffective response to actual security incidents",
          "mitigation_status": "partial",
          "mitigation_recommendations": ["Conduct tabletop exercise", "Update IR contact list", "Practice communication protocols"]
        }
      ],
      "emerging_risks": [
        "AI-powered phishing attacks increasing in sophistication",
        "New data privacy regulations may require additional controls"
      ]
    },
    "compliance_status": {
      "frameworks_assessed": ["SOC2", "ISO27001", "GDPR"],
      "overall_compliance": "partially_compliant",
      "compliance_by_framework": [
        {
          "framework": "SOC2 Type II",
          "compliance_percentage": 82,
          "controls_met": 41,
          "controls_total": 50,
          "gaps": [
            "CC3.1 - Risk assessments not conducted quarterly",
            "CC6.1 - Logical access reviews not current",
            "CC7.2 - System monitoring alerts not tuned"
          ],
          "remediation_priority": "high"
        },
        {
          "framework": "ISO27001",
          "compliance_percentage": 78,
          "controls_met": 91,
          "controls_total": 114,
          "gaps": [
            "A.9.2.5 - Access review not completed",
            "A.16.1.5 - Incident response testing not current",
            "A.15.2.1 - Vendor monitoring incomplete"
          ],
          "remediation_priority": "high"
        },
        {
          "framework": "GDPR",
          "compliance_percentage": 91,
          "controls_met": 41,
          "controls_total": 45,
          "gaps": [
            "Art. 30 - Processing records need update",
            "Art. 32 - Encryption key rotation overdue"
          ],
          "remediation_priority": "medium"
        }
      ]
    },
    "recommendations_summary": {
      "immediate_actions": [
        {
          "action": "Conduct privileged access review for all 47 accounts",
          "reason": "Critical compliance gap; high security risk",
          "deadline": "2026-04-05",
          "owner": "Security Manager"
        },
        {
          "action": "Complete overdue vendor security assessments",
          "reason": "Third-party risk exposure",
          "deadline": "2026-05-05",
          "owner": "Vendor Management"
        }
      ],
      "short_term": [
        {
          "action": "Implement automated access review process",
          "reason": "Prevent future review gaps",
          "deadline": "2026-06-05",
          "owner": "Security Engineering"
        },
        {
          "action": "Conduct incident response tabletop exercise",
          "reason": "Validate IR readiness",
          "deadline": "2026-05-05",
          "owner": "Security Manager"
        },
        {
          "action": "Execute encryption key rotation",
          "reason": "Compliance requirement; security best practice",
          "deadline": "2026-05-05",
          "owner": "Security Engineering"
        }
      ],
      "long_term": [
        {
          "action": "Achieve SOC2 Type II certification readiness",
          "reason": "Customer requirement; competitive advantage",
          "deadline": "2026-09-05",
          "owner": "Security Manager"
        },
        {
          "action": "Implement security orchestration platform",
          "reason": "Improve efficiency; reduce manual processes",
          "deadline": "2026-12-05",
          "owner": "Security Engineering"
        }
      ],
      "investment_required": {"min": 50000, "max": 100000, "currency": "USD"},
      "expected_benefits": {
        "risk_reduction": "40% reduction in identified risks",
        "compliance": "Achieve 95%+ compliance across all frameworks",
        "efficiency": "50% reduction in manual security operations time"
      }
    },
    "trend_analysis": {
      "improving_areas": ["MFA adoption", "Security monitoring coverage"],
      "declining_areas": ["Access review completion", "Training compliance"],
      "stable_areas": ["Encryption coverage", "Incident detection time"],
      "comparison_to_previous": "Overall score improved from 72 to 78 (+6 points). Access controls strengthened but operational consistency has declined. Priority focus needed on executing existing processes consistently."
    },
    "appendix": {
      "methodology_details": "This audit was conducted using a risk-based approach aligned with SOC2 Trust Services Criteria (Security, Availability, Confidentiality), ISO27001:2022 controls, and GDPR requirements. Evidence was collected through system logs, document review, and automated scanning.",
      "data_sources": [
        "IAM system logs",
        "Security information and event management (SIEM)",
        "Learning management system",
        "Policy documents",
        "Access review records"
      ],
      "limitations": [
        "Vendor security data incomplete for 40% of vendors",
        "Some historical data unavailable due to system migration",
        "Employee interviews not conducted as part of this audit"
      ],
      "glossary": {
        "MFA": "Multi-Factor Authentication",
        "SIEM": "Security Information and Event Management",
        "MTTD": "Mean Time to Detect",
        "MTTR": "Mean Time to Respond"
      },
      "references": [
        "SOC2 Trust Services Criteria 2017",
        "ISO27001:2022 Standard",
        "GDPR Regulation (EU) 2016/679"
      ]
    }
  },
  "action_plan": {
    "phase_1_immediate": {
      "timeline": "0-30 days",
      "actions": [
        "Complete privileged access review",
        "Achieve 95% security training completion",
        "Update incident response contact list"
      ],
      "resources_required": {
        "personnel": "Security Manager (20 hrs), HR (10 hrs)",
        "budget": "$5,000"
      }
    },
    "phase_2_short_term": {
      "timeline": "30-90 days",
      "actions": [
        "Complete vendor security assessments",
        "Conduct incident response tabletop",
        "Execute encryption key rotation",
        "Implement automated access review"
      ],
      "resources_required": {
        "personnel": "Security Team (80 hrs), Engineering (40 hrs)",
        "budget": "$35,000"
      }
    },
    "phase_3_long_term": {
      "timeline": "90+ days",
      "actions": [
        "SOC2 Type II readiness assessment",
        "Security orchestration platform implementation",
        "Continuous compliance monitoring setup"
      ],
      "resources_required": {
        "personnel": "Security Team (200 hrs), External consultant (80 hrs)",
        "budget": "$60,000"
      }
    }
  }
}
```
