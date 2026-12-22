import { jsPDF } from "jspdf";


function cleanText(value) {

  return String(value ?? "Not available")

    .replace(/[\u2018\u2019]/g, "'")
    .replace(/[\u201C\u201D]/g, '"')
    .replace(/[\u2013\u2014]/g, "-")
    .replace(/\u2192/g, " -> ")
    .replace(/\u2022/g, "-")
    .replace(/\u2026/g, "...")

    .replace(/[^\x09\x0A\x0D\x20-\xFF]/g, "?");

}


function humanize(value) {

  return String(value)
    .replace(/_/g, " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());

}


export function exportReportPdf(result, jobId, job = {}) {

  if (!result?.report) {

    throw new Error("No completed report is available for export.");

  }


  const doc = new jsPDF({
    orientation: "portrait",
    unit: "mm",
    format: "a4"
  });


  const pageWidth = doc.internal.pageSize.getWidth();

  const pageHeight = doc.internal.pageSize.getHeight();

  const margin = 17;

  const contentWidth = pageWidth - margin * 2;

  const bottomLimit = pageHeight - 23;

  let y = 37;


  doc.setProperties({

    title: "Decimeth Engineering Decision Report",

    subject: cleanText(result.original_decision || job.decision),

    author: "Decimeth Engineering Intelligence",

    creator: "Decimeth"

  });


  function header() {

    doc.setFillColor(18, 20, 24);

    doc.rect(0, 0, pageWidth, 26, "F");


    doc.setTextColor(255, 255, 255);

    doc.setFont("helvetica", "bold");

    doc.setFontSize(21);

    doc.text("Decimeth", margin, 12);


    doc.setFont("helvetica", "normal");

    doc.setFontSize(9);

    doc.setTextColor(190, 194, 203);

    doc.text(
      "ENGINEERING DECISION INTELLIGENCE",
      margin,
      19
    );

  }


  function newPage() {

    doc.addPage();

    header();

    y = 37;

  }


  function ensureSpace(height) {

    if (y + height > bottomLimit) {

      newPage();

    }

  }


  function paragraph(value, options = {}) {

    const size = options.size || 10;

    const indent = options.indent || 0;

    const bold = options.bold || false;

    const lineHeight = size * 0.43 + 1.3;


    doc.setFont("helvetica", bold ? "bold" : "normal");

    doc.setFontSize(size);

    doc.setTextColor(52, 58, 67);


    const lines = doc.splitTextToSize(
      cleanText(value),
      Math.max(30, contentWidth - indent)
    );


    lines.forEach((line) => {

      ensureSpace(lineHeight);

      doc.setFont("helvetica", bold ? "bold" : "normal");

      doc.setFontSize(size);

      doc.setTextColor(52, 58, 67);

      doc.text(line, margin + indent, y);

      y += lineHeight;

    });


    y += 3;

  }


  function section(title) {

    ensureSpace(22);

    y += 4;


    doc.setFillColor(237, 239, 243);

    doc.roundedRect(
      margin,
      y - 5,
      contentWidth,
      11,
      1.5,
      1.5,
      "F"
    );


    doc.setTextColor(23, 26, 31);

    doc.setFont("helvetica", "bold");

    doc.setFontSize(13);

    doc.text(cleanText(title), margin + 4, y + 2);


    y += 15;

  }


  function subheading(title, indent = 0) {

    ensureSpace(12);

    doc.setFont("helvetica", "bold");

    doc.setFontSize(11);

    doc.setTextColor(25, 29, 36);

    doc.text(
      cleanText(title),
      margin + indent,
      y
    );

    y += 7;

  }


  function renderValue(value, indent = 0) {

    const safeIndent = Math.min(indent, 20);


    if (value === null || value === undefined) {

      paragraph("Not available", {
        indent: safeIndent
      });

      return;

    }


    if (Array.isArray(value)) {

      if (!value.length) {

        paragraph("No entries reported.", {
          indent: safeIndent
        });

        return;

      }


      value.forEach((item, index) => {

        if (item !== null && typeof item === "object") {

          subheading(
            `Item ${index + 1}`,
            safeIndent
          );

          renderValue(item, safeIndent + 3);

        } else {

          paragraph(`- ${item}`, {
            indent: safeIndent
          });

        }

      });

      return;

    }


    if (typeof value === "object") {

      const entries = Object.entries(value);

      if (!entries.length) {

        paragraph("No data reported.", {
          indent: safeIndent
        });

        return;

      }


      entries.forEach(([key, item]) => {

        if (item !== null && typeof item === "object") {

          subheading(
            humanize(key),
            safeIndent
          );

          renderValue(item, safeIndent + 3);

        } else {

          const display =
            typeof item === "boolean"
              ? item ? "Yes" : "No"
              : item ?? "Not available";

          paragraph(
            `${humanize(key)}: ${display}`,
            { indent: safeIndent }
          );

        }

      });

      return;

    }


    paragraph(value, {
      indent: safeIndent
    });

  }


  const report = result.report || {};

  const repository = result.repository_statistics || {};

  const scope = result.impact_scope || {};

  const research = result.research_analysis || {};

  const evidence = result.evidence_verification || {};

  const performance = result.performance_metrics || {};


  /* COVER AND REPORT INFORMATION */

  header();


  paragraph("Engineering Decision Report", {
    size: 24,
    bold: true
  });


  paragraph(
    "Repository-grounded engineering impact analysis and decision intelligence.",
    { size: 12 }
  );


  section("Report Information");


  paragraph(
    `Repository: ${result.repository || job.repository || "Not available"}`
  );

  paragraph(
    `Analysis ID: ${jobId || "Not available"}`
  );

  paragraph(
    `Exported on: ${new Date().toLocaleString("en-IN")}`
  );

  paragraph(
    `Repository commit: ${result.commit_sha || job.commit_sha || "Not available"}`
  );


  subheading("Original Engineering Decision");

  paragraph(
    result.original_decision ||
    job.decision ||
    "Not available"
  );


  section("01. Executive Summary");

  renderValue(report.decision_summary);


  subheading("Technical Objective");

  renderValue(report.technical_objective);


  subheading("Parsed Engineering Decision");

  renderValue(result.parsed_decision);


  section("02. Repository Statistics");

  renderValue(repository);


  section("03. Engineering Impact Assessment");

  renderValue(report.impact_summary);


  subheading("Directly Affected Files");

  renderValue(scope.directly_affected_files);


  subheading("Indirectly Affected Files");

  renderValue(scope.indirectly_affected_files);


  subheading("Recommended File Changes");

  renderValue(report.affected_files);


  section("04. Ranked Impact Analysis");


  paragraph(
    "Impact scores prioritize investigation candidates. They are not calibrated probabilities of breakage."
  );


  renderValue(research.impact_rankings);


  section("05. Dependency Relationships");

  renderValue(scope.dependency_relationships);


  section("06. Evidence Verification");


  subheading("Verification Summary");

  renderValue(evidence.summary);


  subheading("Source Evidence Checks");

  renderValue(evidence.source_checks);


  subheading("Dependency Verification");

  renderValue(evidence.dependency_checks);


  subheading("Report Reference Verification");

  renderValue(evidence.report_reference_checks);


  subheading("Verification Limitations");

  renderValue(evidence.limitations);


  section("07. Engineering Risks");

  renderValue(report.risks);


  section("08. Effort Estimation");

  renderValue(report.effort_estimation);


  section("09. Implementation Plan");

  renderValue(report.implementation_plan);


  section("10. Testing Strategy");

  renderValue(report.testing_strategy);


  section("11. Deployment Strategy");

  renderValue(report.deployment_strategy);


  section("12. Engineering Recommendations");

  renderValue(report.recommendations);


  section("13. Research and Methodology");


  renderValue({

    framework: research.framework,

    methodology: research.methodology,

    retrieval_mode: research.retrieval_mode,

    ranking_weights: research.ranking_weights,

    total_ranked_candidates: research.total_ranked_candidates,

    score_interpretation: research.score_interpretation,

    evaluation_status: research.evaluation_status

  });


  section("14. Retrieval Diagnostics");

  renderValue(research.retrieval_diagnostics);


  section("15. Performance Metrics");

  renderValue(performance);


  section("16. Assumptions and Limitations");


  subheading("Assumptions");

  renderValue(report.assumptions);


  subheading("Limitations");

  renderValue(report.limitations);


  section("Important Notice");


  paragraph(
    "This report is generated by Decimeth using repository retrieval, " +
    "dependency analysis, impact ranking and AI-assisted engineering reasoning. " +
    "Recommendations and effort estimates require review by qualified engineers " +
    "before implementation."
  );


  /* PAGE NUMBERS AND FOOTERS */

  const totalPages = doc.getNumberOfPages();


  for (let page = 1; page <= totalPages; page++) {

    doc.setPage(page);


    doc.setDrawColor(215, 218, 224);

    doc.line(
      margin,
      pageHeight - 18,
      pageWidth - margin,
      pageHeight - 18
    );


    doc.setTextColor(120, 125, 135);

    doc.setFont("helvetica", "normal");

    doc.setFontSize(8);


    doc.text(
      "Decimeth | Engineering Intelligence",
      margin,
      pageHeight - 10
    );


    doc.text(
      `Page ${page} of ${totalPages}`,
      pageWidth - margin,
      pageHeight - 10,
      { align: "right" }
    );

  }


  const safeId = String(jobId || "report")
    .replace(/[^a-zA-Z0-9_-]/g, "")
    .slice(0, 12);


  doc.save(`Decimeth-Engineering-Report-${safeId}.pdf`);

}