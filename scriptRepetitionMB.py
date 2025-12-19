"""
Model exported as python.
Name : Model
Group : 
With QGIS : 33400
"""

from qgis.core import QgsProcessing
from qgis.core import QgsProcessingAlgorithm
from qgis.core import QgsProcessingMultiStepFeedback
from qgis.core import QgsProcessingParameterNumber
from qgis.core import QgsProcessingParameterVectorLayer
from qgis.core import QgsProcessingParameterFeatureSink
from qgis.core import QgsProcessingUtils
from qgis.core import QgsExpression
import processing


class Modle(QgsProcessingAlgorithm):

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterNumber('dist_tampon_depart', 'Buffer Distance', type=QgsProcessingParameterNumber.Double, defaultValue=None))
        self.addParameter(QgsProcessingParameterNumber('largeur_forme', 'Shape Width', type=QgsProcessingParameterNumber.Double, defaultValue=None))
        self.addParameter(QgsProcessingParameterVectorLayer('point_de_base', 'Base Points', types=[QgsProcessing.TypeVectorPoint], defaultValue=None))
        self.addParameter(QgsProcessingParameterNumber('iterations', 'Number of Iterations', type=QgsProcessingParameterNumber.Integer, defaultValue=1))
        self.addParameter(QgsProcessingParameterNumber('segments', 'Shape Segments', type=QgsProcessingParameterNumber.Integer, defaultValue=5))
        self.addParameter(QgsProcessingParameterNumber('end_cap_style', 'End Cap Style', type=QgsProcessingParameterNumber.Integer, defaultValue=0))
        self.addParameter(QgsProcessingParameterNumber('join_style', 'Join Style', type=QgsProcessingParameterNumber.Integer, defaultValue=0))
        self.addParameter(QgsProcessingParameterFeatureSink('Fusion', 'Output', type=QgsProcessing.TypeVectorAnyGeometry, createByDefault=True, defaultValue=None))

    def processAlgorithm(self, parameters, context, model_feedback):
        """
        Execute the iterative buffer algorithm with custom shape parameters.
        Creates concentric rings with consistent geometric shapes and precise spacing.
        
        CORRECTED VERSION: 
        - Spacing is now exact (not reduced by ring width)
        - Ring width is now exact (not reduced by geometry operations)
        - All distances calculated from original point (absolute, not cumulative)
        """
        
        iterations = int(parameters['iterations'])
        feedback = QgsProcessingMultiStepFeedback(iterations * 4, model_feedback)
        
        results = {}
        outputs = {}
        
        current_step = 0
        
        # Extract shape parameters for consistent geometry
        segments = int(parameters['segments'])
        end_cap_style = int(parameters['end_cap_style'])
        join_style = int(parameters['join_style'])
        
        spacing = parameters['dist_tampon_depart']
        width = parameters['largeur_forme']
        
        all_rings = []
        
        # Create each ring with absolute distances from the base point
        for i in range(iterations):
            # Calculate absolute distances from origin point
            # Ring i starts at: spacing + (spacing + width) * i
            # Ring i ends at:   spacing + (spacing + width) * i + width
            
            inner_radius = spacing + (spacing + width) * i
            outer_radius = inner_radius + width
            
            # Step 1: Create outer buffer (absolute distance from origin)
            feedback.setCurrentStep(current_step)
            if feedback.isCanceled():
                return {}
                
            alg_params = {
                'DISSOLVE': False,
                'DISTANCE': outer_radius,
                'END_CAP_STYLE': end_cap_style,
                'INPUT': parameters['point_de_base'],
                'JOIN_STYLE': join_style,
                'MITER_LIMIT': 2,
                'SEGMENTS': segments,
                'SEPARATE_DISJOINT': False,
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            outer_buffer = processing.run('native:buffer', alg_params, context=context, feedback=feedback, is_child_algorithm=True)
            current_step += 1

            # Step 2: Create inner buffer (absolute distance from origin)
            feedback.setCurrentStep(current_step)
            if feedback.isCanceled():
                return {}
                
            alg_params = {
                'DISSOLVE': False,
                'DISTANCE': inner_radius,
                'END_CAP_STYLE': end_cap_style,
                'INPUT': parameters['point_de_base'],
                'JOIN_STYLE': join_style,
                'MITER_LIMIT': 2,
                'SEGMENTS': segments,
                'SEPARATE_DISJOINT': False,
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            inner_buffer = processing.run('native:buffer', alg_params, context=context, feedback=feedback, is_child_algorithm=True)
            current_step += 1

            # Step 3: Create ring by difference (outer - inner)
            feedback.setCurrentStep(current_step)
            if feedback.isCanceled():
                return {}
                
            alg_params = {
                'GRID_SIZE': None,
                'INPUT': outer_buffer['OUTPUT'],
                'OVERLAY': inner_buffer['OUTPUT'],
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            ring = processing.run('native:difference', alg_params, context=context, feedback=feedback, is_child_algorithm=True)
            current_step += 1

            # Step 4: Dissolve ring geometry
            feedback.setCurrentStep(current_step)
            if feedback.isCanceled():
                return {}
                
            alg_params = {
                'FIELD': [],
                'INPUT': ring['OUTPUT'],
                'SEPARATE_DISJOINT': False,
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            ring_dissolved = processing.run('native:dissolve', alg_params, context=context, feedback=feedback, is_child_algorithm=True)
            current_step += 1

            all_rings.append(ring_dissolved['OUTPUT'])

        # Merge all rings into final output
        if len(all_rings) > 1:
            alg_params = {
                'CRS': None,
                'LAYERS': all_rings,
                'OUTPUT': parameters['Fusion']
            }
            outputs['final_merge'] = processing.run('native:mergevectorlayers', alg_params, context=context, feedback=feedback, is_child_algorithm=True)
            results['Fusion'] = outputs['final_merge']['OUTPUT']
        else:
            # Single iteration case
            results['Fusion'] = all_rings[0]

        return results

    def name(self):
        return 'Model'

    def displayName(self):
        return 'Repetitor Model'

    def group(self):
        return ''

    def groupId(self):
        return ''

    def createInstance(self):
        return Modle()