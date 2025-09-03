"""
Validation service for personality and data consistency
"""

from typing import Dict, List, Any, Optional, Tuple
from models.agent_models import PersonalityProfile, AppearanceProfile

class ValidationService:
    def __init__(self):
        self.validation_rules = self._load_validation_rules()
    
    def _load_validation_rules(self) -> Dict[str, Any]:
        """Load personality validation rules"""
        return {
            "contradictory_traits": [
                # Traits that shouldn't both be very high
                ("behavior.dominance", "behavior.obedience", 70, 70),
                ("emotions.independence", "emotions.neediness", 80, 80),
                ("extended_traits.independence", "behavior.obedience", 85, 85),
                ("core_traits.extraversion", "emotions.neediness", 80, 75),
                ("behavior.impulsiveness", "core_traits.conscientiousness", 80, 85),
                ("emotions.emotional_stability", "emotions.moodiness", 80, 70),
                ("behavior.risk_taking", "core_traits.neuroticism", 80, 75)
            ],
            "required_correlations": [
                # Traits that should correlate positively
                ("extended_traits.empathy", "core_traits.agreeableness", 0.3),
                ("extended_traits.assertiveness", "core_traits.extraversion", 0.4),
                ("extended_traits.emotional_intelligence", "extended_traits.empathy", 0.5),
                ("behavior.reliability", "core_traits.conscientiousness", 0.4),
                ("behavior.organization", "core_traits.conscientiousness", 0.5)
            ],
            "archetype_constraints": {
                "shy": {
                    "core_traits.extraversion": (10, 40),
                    "extended_traits.assertiveness": (10, 50),
                    "communication_style.directness": (10, 50)
                },
                "confident": {
                    "core_traits.extraversion": (60, 95),
                    "extended_traits.assertiveness": (70, 95),
                    "behavior.dominance": (50, 90)
                },
                "intellectual": {
                    "extended_traits.intelligence": (70, 95),
                    "intelligence.overall_iq": (110, 180),
                    "extended_traits.creativity": (60, 95)
                },
                "caring": {
                    "core_traits.agreeableness": (70, 95),
                    "extended_traits.empathy": (75, 95),
                    "extended_traits.emotional_intelligence": (70, 95)
                },
                "playful": {
                    "extended_traits.spontaneity": (70, 95),
                    "communication_style.flirtatiousness": (60, 90),
                    "emotions.passion": (70, 95)
                }
            }
        }
    
    def validate_personality_consistency(self, personality: PersonalityProfile) -> bool:
        """Validate personality for internal consistency"""
        errors = []
        warnings = []
        
        # Check contradictory traits
        contradictions = self._check_contradictory_traits(personality)
        errors.extend(contradictions)
        
        # Check required correlations
        correlation_issues = self._check_correlations(personality)
        warnings.extend(correlation_issues)
        
        # Check archetype constraints
        archetype_issues = self._check_archetype_constraints(personality)
        errors.extend(archetype_issues)
        
        # Check value consistency
        value_issues = self._check_value_consistency(personality)
        warnings.extend(value_issues)
        
        # Return True if no critical errors
        return len(errors) == 0
    
    def validate_personality_detailed(self, personality: PersonalityProfile) -> Dict[str, Any]:
        """Detailed personality validation with specific feedback"""
        errors = []
        warnings = []
        suggestions = []
        
        # Check contradictory traits
        contradictions = self._check_contradictory_traits(personality)
        errors.extend(contradictions)
        
        # Check required correlations
        correlation_issues = self._check_correlations(personality)
        warnings.extend(correlation_issues)
        
        # Check archetype constraints
        archetype_issues = self._check_archetype_constraints(personality)
        errors.extend(archetype_issues)
        
        # Check value consistency
        value_issues = self._check_value_consistency(personality)
        warnings.extend(value_issues)
        
        # Generate suggestions
        suggestions = self._generate_personality_suggestions(personality)
        
        return {
            "is_valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "suggestions": suggestions,
            "consistency_score": self._calculate_consistency_score(personality)
        }
    
    def validate_appearance_consistency(self, appearance: AppearanceProfile) -> bool:
        """Validate appearance for consistency"""
        errors = []
        
        # Check physical consistency
        physical_issues = self._check_physical_consistency(appearance)
        errors.extend(physical_issues)
        
        # Check color harmony
        color_issues = self._check_color_harmony(appearance)
        errors.extend(color_issues)
        
        # Check style consistency
        style_issues = self._check_style_consistency(appearance)
        errors.extend(style_issues)
        
        return len(errors) == 0
    
    def _check_contradictory_traits(self, personality: PersonalityProfile) -> List[str]:
        """Check for contradictory personality traits"""
        errors = []
        
        for trait1_path, trait2_path, threshold1, threshold2 in self.validation_rules["contradictory_traits"]:
            value1 = self._get_nested_value(personality, trait1_path)
            value2 = self._get_nested_value(personality, trait2_path)
            
            if value1 is not None and value2 is not None:
                if value1 >= threshold1 and value2 >= threshold2:
                    errors.append(
                        f"Contradictory traits: High {trait1_path.split('.')[-1]} "
                        f"({value1}) and high {trait2_path.split('.')[-1]} ({value2}) "
                        f"are inconsistent"
                    )
        
        return errors
    
    def _check_correlations(self, personality: PersonalityProfile) -> List[str]:
        """Check required trait correlations"""
        warnings = []
        
        for trait1_path, trait2_path, min_correlation in self.validation_rules["required_correlations"]:
            value1 = self._get_nested_value(personality, trait1_path)
            value2 = self._get_nested_value(personality, trait2_path)
            
            if value1 is not None and value2 is not None:
                # Simple correlation check (should be more sophisticated)
                correlation = abs(value1 - value2) / 100.0
                if correlation > (1.0 - min_correlation):
                    warnings.append(
                        f"Low correlation between {trait1_path.split('.')[-1]} "
                        f"and {trait2_path.split('.')[-1]} - consider adjusting"
                    )
        
        return warnings
    
    def _check_archetype_constraints(self, personality: PersonalityProfile) -> List[str]:
        """Check archetype-specific constraints"""
        errors = []
        
        archetype = personality.primary_archetype.value if hasattr(personality.primary_archetype, 'value') else str(personality.primary_archetype)
        
        if archetype in self.validation_rules["archetype_constraints"]:
            constraints = self.validation_rules["archetype_constraints"][archetype]
            
            for trait_path, (min_val, max_val) in constraints.items():
                value = self._get_nested_value(personality, trait_path)
                
                if value is not None:
                    if value < min_val or value > max_val:
                        errors.append(
                            f"{archetype.title()} archetype constraint violated: "
                            f"{trait_path.split('.')[-1]} should be between {min_val}-{max_val}, "
                            f"but is {value}"
                        )
        
        return errors
    
    def _check_value_consistency(self, personality: PersonalityProfile) -> List[str]:
        """Check value consistency"""
        warnings = []
        
        # Check if values align with personality traits
        if personality.values.family > 80 and personality.extended_traits.independence > 85:
            warnings.append("High family values with very high independence may be inconsistent")
        
        if personality.values.career > 85 and personality.behavior.work_life_balance < 30:
            warnings.append("High career focus with low work-life balance may cause stress")
        
        if personality.values.freedom > 85 and personality.behavior.obedience > 75:
            warnings.append("High freedom values with high obedience may be contradictory")
        
        return warnings
    
    def _check_physical_consistency(self, appearance: AppearanceProfile) -> List[str]:
        """Check physical appearance consistency"""
        errors = []
        
        # Check height/weight consistency
        height_cm = appearance.physical.height
        weight_kg = appearance.physical.weight
        
        if height_cm and weight_kg:
            bmi = weight_kg / ((height_cm / 100) ** 2)
            
            body_type = appearance.body.body_type
            
            # Check BMI consistency with body type
            if body_type == "slim" and bmi > 22:
                errors.append("BMI inconsistent with slim body type")
            elif body_type == "plus-size" and bmi < 25:
                errors.append("BMI inconsistent with plus-size body type")
        
        # Check age consistency
        age = appearance.physical.age
        if age < 18:
            errors.append("Age must be 18 or older")
        
        return errors
    
    def _check_color_harmony(self, appearance: AppearanceProfile) -> List[str]:
        """Check color harmony in appearance"""
        warnings = []
        
        # This would implement color theory validation
        # For now, just basic checks
        
        hair_color = appearance.hair.color
        eye_color = appearance.face.eye_color
        skin_tone = appearance.face.skin_tone
        
        # Add color harmony validation logic here
        
        return warnings
    
    def _check_style_consistency(self, appearance: AppearanceProfile) -> List[str]:
        """Check style consistency"""
        warnings = []
        
        # Check if clothing style matches personality
        clothing_style = appearance.clothing.style
        
        # Add style consistency checks here
        
        return warnings
    
    def _generate_personality_suggestions(self, personality: PersonalityProfile) -> List[str]:
        """Generate suggestions for personality improvement"""
        suggestions = []
        
        # Analyze personality and suggest improvements
        if personality.core_traits.extraversion < 30 and personality.communication_style.flirtatiousness > 70:
            suggestions.append("Consider increasing extraversion to match high flirtatiousness")
        
        if personality.extended_traits.intelligence > 85 and personality.intelligence.overall_iq < 110:
            suggestions.append("Consider increasing IQ to match high intelligence trait")
        
        if personality.behavior.reliability > 85 and personality.core_traits.conscientiousness < 60:
            suggestions.append("High reliability should correlate with higher conscientiousness")
        
        return suggestions
    
    def _calculate_consistency_score(self, personality: PersonalityProfile) -> float:
        """Calculate overall personality consistency score (0-100)"""
        score = 100.0
        
        # Deduct points for contradictions
        contradictions = self._check_contradictory_traits(personality)
        score -= len(contradictions) * 15
        
        # Deduct points for archetype violations
        archetype_issues = self._check_archetype_constraints(personality)
        score -= len(archetype_issues) * 10
        
        # Deduct points for correlation issues
        correlation_issues = self._check_correlations(personality)
        score -= len(correlation_issues) * 5
        
        return max(0.0, score)
    
    def _get_nested_value(self, obj: Any, path: str) -> Optional[Any]:
        """Get nested attribute value using dot notation"""
        try:
            parts = path.split('.')
            current = obj
            
            for part in parts:
                if hasattr(current, part):
                    current = getattr(current, part)
                else:
                    return None
            
            return current
        except:
            return None
    
    def suggest_personality_adjustments(self, personality: PersonalityProfile) -> Dict[str, Any]:
        """Suggest specific personality adjustments"""
        validation_result = self.validate_personality_detailed(personality)
        
        if validation_result["is_valid"]:
            return {"message": "Personality is already consistent", "adjustments": []}
        
        adjustments = []
        
        # Generate specific adjustment suggestions based on errors
        for error in validation_result["errors"]:
            if "Contradictory traits" in error:
                # Parse the error and suggest adjustments
                adjustments.append({
                    "type": "trait_adjustment",
                    "description": error,
                    "suggestion": "Consider reducing one of the conflicting traits"
                })
            elif "archetype constraint violated" in error:
                adjustments.append({
                    "type": "archetype_alignment",
                    "description": error,
                    "suggestion": "Adjust trait to match archetype expectations"
                })
        
        return {
            "consistency_score": validation_result["consistency_score"],
            "adjustments": adjustments,
            "warnings": validation_result["warnings"],
            "suggestions": validation_result["suggestions"]
        }
    
    def validate_agent_creation_data(self, agent_data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate complete agent creation data"""
        errors = []
        warnings = []
        
        # Validate required fields
        required_fields = ["name", "personality", "appearance"]
        for field in required_fields:
            if field not in agent_data or not agent_data[field]:
                errors.append(f"Required field '{field}' is missing")
        
        # Validate name
        if "name" in agent_data:
            name = agent_data["name"]
            if len(name) < 1 or len(name) > 100:
                errors.append("Name must be between 1 and 100 characters")
            
            if not name.replace(" ", "").replace("-", "").replace("_", "").isalnum():
                warnings.append("Name contains special characters")
        
        # Validate personality if present
        if "personality" in agent_data and agent_data["personality"]:
            try:
                personality = PersonalityProfile(**agent_data["personality"])
                personality_validation = self.validate_personality_detailed(personality)
                
                if not personality_validation["is_valid"]:
                    errors.extend(personality_validation["errors"])
                
                warnings.extend(personality_validation["warnings"])
                
            except Exception as e:
                errors.append(f"Invalid personality data: {str(e)}")
        
        # Validate appearance if present
        if "appearance" in agent_data and agent_data["appearance"]:
            try:
                appearance = AppearanceProfile(**agent_data["appearance"])
                if not self.validate_appearance_consistency(appearance):
                    warnings.append("Appearance may have consistency issues")
                    
            except Exception as e:
                errors.append(f"Invalid appearance data: {str(e)}")
        
        return {
            "is_valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings
        }