# intelligent_decision_engine.py

import os, json, logging
from pathlib import Path
from typing import Dict, List, Tuple, Any, Optional
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
import statistics

# Import your existing modules

from idanalyzer_check import idanalyzer_scan
from analyze_folder import ocr_with_google, get_vision_client
from security_nsfw import is_nsfw


class DocumentType(Enum):
    PASSPORT = “passport”
    DRIVERS_LICENSE = “drivers_license”
    NATIONAL_ID = “national_id”
    UNKNOWN = “unknown”

    class FieldType(Enum):
        PASSPORT_NUMBER = “passport_number”
        FIRST_NAME = “first_name”
        LAST_NAME = “last_name”
        DATE_OF_BIRTH = “date_of_birth”
        EXPIRY_DATE = “expiry_date”
        COUNTRY = “country”
        MRZ = “mrz”
        PHOTO_QUALITY = “photo_quality”

        @dataclass
        class ProviderPerformance:
            provider_name: str

        field_type: FieldType
        confidence_score: float
        extracted_value: str
        processing_time: float
        success: bool

        @dataclass
        class ProviderResult:
            provider_name: str

        success: bool
        confidence_score: float
        extracted_data: Dict[str, str]
        processing_time: float
        field_performances: List[ProviderPerformance]
        error_message: str = “”

        @dataclass
        class IntelligentDecision:
            final_decision: str  # “APPROVED”, “REJECTED”, “REVIEW_REQUIRED”

        overall_confidence: float
        primary_reason: str
        field_analysis: Dict[str, Dict[str, Any]]  # field -> {best_provider, confidence, value, alternatives}
        provider_rankings: Dict[str, float]  # provider -> overall score
        conflicts: List[str]
        security_flags: List[str]
        recommendations: List[str]

        class IntelligentDecisionEngine:
            def **init ** (self):

        self.logger = logging.getLogger(**name **)

        ```
        # Provider specialization knowledge (learned from experience)
        self.provider_strengths = {
            "IDAnalyzer": {
                FieldType.PASSPORT_NUMBER: 0.95,
                FieldType.DATE_OF_BIRTH: 0.90,
                FieldType.EXPIRY_DATE: 0.92,
                FieldType.COUNTRY: 0.88,
                FieldType.FIRST_NAME: 0.85,
                FieldType.LAST_NAME: 0.85,
                FieldType.MRZ: 0.70
            },
            "GoogleVision": {
                FieldType.MRZ: 0.95,
                FieldType.FIRST_NAME: 0.80,
                FieldType.LAST_NAME: 0.80,
                FieldType.PASSPORT_NUMBER: 0.75,
                FieldType.DATE_OF_BIRTH: 0.70,
                FieldType.EXPIRY_DATE: 0.70,
                FieldType.PHOTO_QUALITY: 0.90
            },
            "Mindee": {
                FieldType.PASSPORT_NUMBER: 0.90,
                FieldType.FIRST_NAME: 0.88,
                FieldType.LAST_NAME: 0.88,
                FieldType.DATE_OF_BIRTH: 0.85,
                FieldType.EXPIRY_DATE: 0.87,
                FieldType.COUNTRY: 0.92,
                FieldType.MRZ: 0.85
            }
        }

        # Decision thresholds
        self.auto_approve_threshold = 0.85
        self.auto_reject_threshold = 0.30
        self.conflict_penalty = 0.15
        self.consensus_bonus = 0.10

        def analyze_document(self, image_path: Path) -> IntelligentDecision:
            """Main intelligent analysis function"""
            start_time = datetime.now()

            self.logger.info(f"Starting intelligent analysis of {image_path}")

            # Step 1: Security pre-screening
            security_flags = self._security_precheck(image_path)
            if "NSFW_CONTENT" in security_flags:
                return self._create_rejection_decision("Content violates security policy", security_flags)

            # Step 2: Document type detection
            doc_type = self._detect_document_type(image_path)

            # Step 3: Run all providers
            provider_results = []

            # IDAnalyzer
            ida_result = self._run_idanalyzer(image_path)
            provider_results.append(ida_result)

            # Google Vision
            vision_result = self._run_google_vision(image_path)
            provider_results.append(vision_result)

            # TODO: Add Mindee when integration is fixed
            # mindee_result = self._run_mindee(image_path)
            # provider_results.append(mindee_result)

            # Step 4: Intelligent field-by-field analysis
            field_analysis = self._analyze_fields_intelligently(provider_results, doc_type)

            # Step 5: Detect conflicts and anomalies
            conflicts = self._detect_intelligent_conflicts(field_analysis)

            # Step 6: Calculate provider rankings
            provider_rankings = self._calculate_provider_rankings(provider_results, field_analysis)

            # Step 7: Make final intelligent decision
            decision = self._make_intelligent_decision(
                field_analysis, provider_rankings, conflicts, security_flags
            )

            processing_time = (datetime.now() - start_time).total_seconds()
            self.logger.info(f"Intelligent analysis completed in {processing_time:.2f}s")

            return decision

        def _security_precheck(self, image_path: Path) -> List[str]:
            """Security screening before processing"""
            flags = []
            try:
                if is_nsfw(str(image_path), threshold=0.25):
                    flags.append("NSFW_CONTENT")
                    self.logger.warning(f"NSFW content detected in {image_path}")
            except Exception as e:
                flags.append("SECURITY_CHECK_FAILED")
                self.logger.error(f"Security check failed: {e}")
            return flags

        def _detect_document_type(self, image_path: Path) -> DocumentType:
            """Detect document type (passport, ID, etc.)"""
            # Simple heuristic - can be improved with ML
            filename = image_path.name.lower()
            if "passport" in filename:
                return DocumentType.PASSPORT
            elif "license" in filename or "dl" in filename:
                return DocumentType.DRIVERS_LICENSE
            elif "id" in filename:
                return DocumentType.NATIONAL_ID
            return DocumentType.UNKNOWN

        def _run_idanalyzer(self, image_path: Path) -> ProviderResult:
            """Run IDAnalyzer with performance tracking"""
            start_time = datetime.now()

            try:
                result, error = idanalyzer_scan(image_path)
                processing_time = (datetime.now() - start_time).total_seconds()

                if error:
                    return ProviderResult(
                        provider_name="IDAnalyzer",
                        success=False,
                        confidence_score=0.0,
                        extracted_data={},
                        processing_time=processing_time,
                        field_performances=[],
                        error_message=error
                    )

                # Calculate field-by-field performance
                field_performances = self._calculate_field_performances("IDAnalyzer", result)

                # Overall confidence from auth_score
                auth_score = result.get("ida_auth_score", "")
                overall_confidence = self._parse_confidence_score(auth_score)

                # Normalize data
                normalized_data = {
                    k.replace("ida_", ""): v for k, v in result.items()
                    if k.startswith("ida_") and v
                }

                return ProviderResult(
                    provider_name="IDAnalyzer",
                    success=True,
                    confidence_score=overall_confidence,
                    extracted_data=normalized_data,
                    processing_time=processing_time,
                    field_performances=field_performances
                )

            except Exception as e:
                processing_time = (datetime.now() - start_time).total_seconds()
                return ProviderResult(
                    provider_name="IDAnalyzer",
                    success=False,
                    confidence_score=0.0,
                    extracted_data={},
                    processing_time=processing_time,
                    field_performances=[],
                    error_message=str(e)
                )

        def _run_google_vision(self, image_path: Path) -> ProviderResult:
            """Run Google Vision with performance tracking"""
            start_time = datetime.now()

            try:
                client = get_vision_client()
                result = ocr_with_google(client, image_path)
                processing_time = (datetime.now() - start_time).total_seconds()

                # Calculate field-by-field performance
                field_performances = self._calculate_field_performances("GoogleVision", result)

                # Calculate overall confidence
                overall_confidence = self._calculate_vision_confidence(result)

                return ProviderResult(
                    provider_name="GoogleVision",
                    success=bool(result.get("has_text") == "TRUE"),
                    confidence_score=overall_confidence,
                    extracted_data=result,
                    processing_time=processing_time,
                    field_performances=field_performances
                )

            except Exception as e:
                processing_time = (datetime.now() - start_time).total_seconds()
                return ProviderResult(
                    provider_name="GoogleVision",
                    success=False,
                    confidence_score=0.0,
                    extracted_data={},
                    processing_time=processing_time,
                    field_performances=[],
                    error_message=str(e)
                )

        def _calculate_field_performances(self, provider_name: str, data: Dict[str, str]) -> List[ProviderPerformance]:
            """Calculate performance for each field"""
            performances = []

            field_mapping = {
                "passport_number": FieldType.PASSPORT_NUMBER,
                "first_name": FieldType.FIRST_NAME,
                "last_name": FieldType.LAST_NAME,
                "date_of_birth": FieldType.DATE_OF_BIRTH,
                "dob": FieldType.DATE_OF_BIRTH,
                "expiry_date": FieldType.EXPIRY_DATE,
                "expiry": FieldType.EXPIRY_DATE,
                "country": FieldType.COUNTRY,
                "mrz": FieldType.MRZ
            }

            for field_name, field_type in field_mapping.items():
                value = data.get(field_name, "")
                if value:
                    # Calculate confidence based on provider strength and data quality
                    base_confidence = self.provider_strengths.get(provider_name, {}).get(field_type, 0.5)
                    data_quality = self._assess_data_quality(field_type, value)
                    final_confidence = base_confidence * data_quality

                    performances.append(ProviderPerformance(
                        provider_name=provider_name,
                        field_type=field_type,
                        confidence_score=final_confidence,
                        extracted_value=value,
                        processing_time=0.0,  # Individual field time not tracked
                        success=True
                    ))

            return performances

        def _assess_data_quality(self, field_type: FieldType, value: str) -> float:
            """Assess quality of extracted data"""
            if not value or not value.strip():
                return 0.0

            value = value.strip()

            if field_type == FieldType.PASSPORT_NUMBER:
                # Passport numbers are usually 6-12 alphanumeric chars
                if 6 <= len(value) <= 12 and value.isalnum():
                    return 1.0
                return 0.6

            elif field_type in [FieldType.FIRST_NAME, FieldType.LAST_NAME]:
                # Names should be alphabetic, reasonable length
                if 2 <= len(value) <= 30 and value.replace(" ", "").isalpha():
                    return 1.0
                return 0.7

            elif field_type in [FieldType.DATE_OF_BIRTH, FieldType.EXPIRY_DATE]:
                # Check date format
                if len(value) >= 8 and any(sep in value for sep in ["-", "/", "."]):
                    return 1.0
                return 0.5

            elif field_type == FieldType.MRZ:
                # MRZ should be long and contain specific chars
                if len(value) > 40 and "<" in value:
                    return 1.0
                return 0.6

            return 0.8  # Default

        def _analyze_fields_intelligently(self, provider_results: List[ProviderResult], doc_type: DocumentType) -> Dict[
            str, Dict[str, Any]]:
            """Intelligent field-by-field analysis"""
            field_analysis = {}

            # Get all field types mentioned by any provider
            all_field_types = set()
            for result in provider_results:
                for perf in result.field_performances:
                    all_field_types.add(perf.field_type)

            # Analyze each field
            for field_type in all_field_types:
                field_candidates = []

                # Collect all provider results for this field
                for result in provider_results:
                    for perf in result.field_performances:
                        if perf.field_type == field_type:
                            field_candidates.append({
                                "provider": perf.provider_name,
                                "value": perf.extracted_value,
                                "confidence": perf.confidence_score,
                                "success": perf.success
                            })

                if field_candidates:
                    # Find the best provider for this field
                    best_candidate = max(field_candidates, key=lambda x: x["confidence"])

                    # Calculate consensus
                    values = [c["value"].upper().strip() for c in field_candidates]
                    consensus = len(set(values)) == 1

                    field_analysis[field_type.value] = {
                        "best_provider": best_candidate["provider"],
                        "best_value": best_candidate["value"],
                        "best_confidence": best_candidate["confidence"],
                        "consensus": consensus,
                        "all_candidates": field_candidates,
                        "conflict": not consensus
                    }

            return field_analysis

        def _detect_intelligent_conflicts(self, field_analysis: Dict[str, Dict[str, Any]]) -> List[str]:
            """Detect conflicts using domain knowledge"""
            conflicts = []

            # Check for direct field conflicts
            for field_name, analysis in field_analysis.items():
                if analysis["conflict"]:
                    candidates = analysis["all_candidates"]
                    values = [c["value"] for c in candidates]
                    providers = [c["provider"] for c in candidates]
                    conflicts.append(f"Field {field_name}: {providers} extracted different values: {values}")

            # Check for logical consistency
            dob = field_analysis.get("date_of_birth", {}).get("best_value", "")
            expiry = field_analysis.get("expiry_date", {}).get("best_value", "")

            if dob and expiry:
                # TODO: Add date parsing and validation
                # For now, just check if they look like dates
                if len(dob) < 8 or len(expiry) < 8:
                    conflicts.append("Date fields appear incomplete or malformed")

            return conflicts

        def _calculate_provider_rankings(self, provider_results: List[ProviderResult],
                                         field_analysis: Dict[str, Dict[str, Any]]) -> Dict[str, float]:
            """Calculate overall provider performance rankings"""
            rankings = {}

            for result in provider_results:
                if not result.success:
                    rankings[result.provider_name] = 0.0
                    continue

                # Base score from overall confidence
                base_score = result.confidence_score

                # Bonus for being the best provider for fields
                field_leadership_bonus = 0.0
                for field_name, analysis in field_analysis.items():
                    if analysis["best_provider"] == result.provider_name:
                        field_leadership_bonus += 0.05  # 5% bonus per field leadership

                # Speed bonus (faster is better)
                speed_bonus = max(0.0, 0.1 - (result.processing_time / 10.0))  # Up to 10% bonus for speed

                final_score = min(1.0, base_score + field_leadership_bonus + speed_bonus)
                rankings[result.provider_name] = final_score

            return rankings

        def _make_intelligent_decision(self, field_analysis: Dict[str, Dict[str, Any]],
                                       provider_rankings: Dict[str, float],
                                       conflicts: List[str],
                                       security_flags: List[str]) -> IntelligentDecision:
            """Make the final intelligent decision"""

            # Calculate overall confidence using field-weighted approach
            critical_fields = ["passport_number", "first_name", "last_name", "date_of_birth"]
            total_weight = 0.0
            weighted_confidence = 0.0

            for field_name in critical_fields:
                if field_name in field_analysis:
                    confidence = field_analysis[field_name]["best_confidence"]
                    weight = 1.0
                    if field_name == "passport_number":
                        weight = 2.0  # Passport number is most critical

                    weighted_confidence += confidence * weight
                    total_weight += weight

            overall_confidence = weighted_confidence / total_weight if total_weight > 0 else 0.0

            # Apply modifiers
            if conflicts:
                overall_confidence -= self.conflict_penalty

            if len([r for r in provider_rankings.values() if r > 0.7]) >= 2:
                overall_confidence += self.consensus_bonus  # Bonus for provider agreement

            overall_confidence = max(0.0, min(1.0, overall_confidence))

            # Make decision
            if overall_confidence >= self.auto_approve_threshold and not conflicts:
                status = "APPROVED"
                reason = f"High confidence ({overall_confidence:.2f}) with strong provider consensus"
            elif overall_confidence <= self.auto_reject_threshold:
                status = "REJECTED"
                reason = f"Low confidence ({overall_confidence:.2f}) indicates potential fraud"
            else:
                status = "REVIEW_REQUIRED"
                reason = f"Medium confidence ({overall_confidence:.2f}) requires human review"
                if conflicts:
                    reason += f" with {len(conflicts)} field conflicts"

            # Generate recommendations
            recommendations = self._generate_recommendations(field_analysis, provider_rankings, conflicts)

            return IntelligentDecision(
                final_decision=status,
                overall_confidence=overall_confidence,
                primary_reason=reason,
                field_analysis=field_analysis,
                provider_rankings=provider_rankings,
                conflicts=conflicts,
                security_flags=security_flags,
                recommendations=recommendations
            )

        def _generate_recommendations(self, field_analysis: Dict[str, Dict[str, Any]],
                                      provider_rankings: Dict[str, float],
                                      conflicts: List[str]) -> List[str]:
            """Generate actionable recommendations"""
            recommendations = []

            # Provider-specific recommendations
            best_provider = max(provider_rankings.items(), key=lambda x: x[1])[0] if provider_rankings else None
            if best_provider:
                recommendations.append(f"Primary verification by {best_provider} (highest overall score)")

            # Field-specific recommendations
            for field_name, analysis in field_analysis.items():
                if analysis["conflict"]:
                    recommendations.append(f"Manual review required for {field_name} due to provider disagreement")
                elif analysis["best_confidence"] < 0.6:
                    recommendations.append(f"Low confidence in {field_name}, consider additional verification")

            # Security recommendations
            if conflicts:
                recommendations.append("Document authenticity verification recommended due to conflicts")

            return recommendations

        def _parse_confidence_score(self, score_str: str) -> float:
            """Parse confidence score from string"""
            if not score_str:
                return 0.5
            try:
                score = float(score_str)
                return min(score / 100.0, 1.0) if score > 1 else max(0.0, min(score, 1.0))
            except:
                return 0.5

        def _calculate_vision_confidence(self, result: Dict[str, str]) -> float:
            """Calculate confidence for Google Vision results"""
            if result.get("has_text") != "TRUE":
                return 0.0

            base_score = 0.5
            if result.get("mrz"):
                base_score += 0.3

            critical_fields = ["passport_number", "first_name", "last_name", "date_of_birth"]
            filled_count = sum(1 for field in critical_fields if result.get(field, "").strip())
            base_score += (filled_count / len(critical_fields)) * 0.2

            return min(1.0, base_score)

        def _create_rejection_decision(self, reason: str, security_flags: List[str]) -> IntelligentDecision:
            """Create a rejection decision"""
            return IntelligentDecision(
                final_decision="REJECTED",
                overall_confidence=0.0,
                primary_reason=reason,
                field_analysis={},
                provider_rankings={},
                conflicts=[],
                security_flags=security_flags,
                recommendations=["Document rejected due to security policy violation"]
            )

        def get_detailed_report(self, decision: IntelligentDecision) -> str:
            """Generate detailed analysis report"""
            report = []
            report.append("=" * 60)
            report.append("VERIFYCHAIN INTELLIGENT ANALYSIS REPORT")
            report.append("=" * 60)

            # Summary
            report.append(f"DECISION: {decision.final_decision}")
            report.append(f"CONFIDENCE: {decision.overall_confidence:.1%}")
            report.append(f"REASON: {decision.primary_reason}")
            report.append("")

            # Provider Rankings
            if decision.provider_rankings:
                report.append("PROVIDER PERFORMANCE RANKINGS:")
                sorted_providers = sorted(decision.provider_rankings.items(), key=lambda x: x[1], reverse=True)
                for i, (provider, score) in enumerate(sorted_providers, 1):
                    report.append(f"{i}. {provider}: {score:.1%}")
                report.append("")

            # Field Analysis
            if decision.field_analysis:
                report.append("FIELD-BY-FIELD ANALYSIS:")
                for field_name, analysis in decision.field_analysis.items():
                    report.append(f"{field_name.upper()}:")
                    report.append(f"  Best Provider: {analysis['best_provider']}")
                    report.append(f"  Value: {analysis['best_value']}")
                    report.append(f"  Confidence: {analysis['best_confidence']:.1%}")
                    report.append(f"  Consensus: {'Yes' if analysis['consensus'] else 'No'}")
                    report.append("")

            # Conflicts
            if decision.conflicts:
                report.append("CONFLICTS DETECTED:")
                for i, conflict in enumerate(decision.conflicts, 1):
                    report.append(f"{i}. {conflict}")
                report.append("")

            # Recommendations
            if decision.recommendations:
                report.append("RECOMMENDATIONS:")
                for i, rec in enumerate(decision.recommendations, 1):
                    report.append(f"{i}. {rec}")

            report.append("=" * 60)
            return "\n".join(report)

        ```

        # CLI interface

        if ** name ** == “ ** main ** ”:
            import sys

        ```
        if len(sys.argv) != 2:
            print("Usage: python intelligent_decision_engine.py <image_path>")
            sys.exit(1)

        # Setup logging
        logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

        engine = IntelligentDecisionEngine()
        image_path = Path(sys.argv[1])

        if not image_path.exists():
            print(f"Error: {image_path} not found")
            sys.exit(1)

        # Run intelligent analysis
        decision = engine.analyze_document(image_path)

        # Print detailed report
        print(engine.get_detailed_report(decision))
        ```