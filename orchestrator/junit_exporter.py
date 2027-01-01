from __future__ import annotations 

import json
import xml.etree.ElementTree as ET
from dataclasses import asdict
from pathlib import Path
from orchestrator.models import RunReport

def write_reports(report: RunReport, output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)

    json_path = output_dir / "report.json"
    json_path.write_text(json.dumps(asdict(report), indent=2), encoding="utf-8")

    testsuite = ET.Element(
        "testsuite",
        attrib={
            "name": report.scenario_name,
            "tests": "1",
            "failures": "0" if report.passed else "1",
        },
    )
    testcase = ET.SubElement(
        testsuite,
        "testcase",
        attrib={
            "classname": f"stil.{report.adapter}",
            "name": f"{report.scenario_name}_seed_{report.seed}",
        },
    )
    if not report.passed:
        msg = "; ".join(f"{v.code}: {v.message}" for v in report.violations) or "Scenario failed"
        failure = ET.SubElement(testcase, "failure", attrib={"message": msg})
        failure.text = msg

    xml_path = output_dir / "junit.xml"
    ET.ElementTree(testsuite).write(xml_path, encoding="utf-8", xml_declaration=True)
    return json_path, xml_path
