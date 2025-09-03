import React, { useState, useCallback } from 'react'
import { AppearanceProfile } from '../../types/agent'
import { SliderInput } from '../common/SliderInput'
import { SelectInput } from '../common/SelectInput'
import { VisualPreview } from '../VisualPreview'
import './AppearanceEditor.css'

interface AppearanceEditorProps {
  appearance: AppearanceProfile
  onChange: (appearance: AppearanceProfile) => void
  agentName: string
}

type AppearanceSection =
  | 'physical'
  | 'face'
  | 'hair'
  | 'body'
  | 'intimate'
  | 'clothing'
  | 'makeup'
  | 'accessories'

export const AppearanceEditor: React.FC<AppearanceEditorProps> = ({
  appearance,
  onChange,
  agentName
}) => {
  const [activeSection, setActiveSection] = useState<AppearanceSection>('physical')

  const updateAppearance = useCallback((updates: Partial<AppearanceProfile>) => {
    onChange({
      ...appearance,
      ...updates
    })
  }, [appearance, onChange])

  const updateNestedField = useCallback((
    section: keyof AppearanceProfile,
    field: string,
    value: any
  ) => {
    updateAppearance({
      [section]: {
        ...appearance[section],
        [field]: value
      }
    })
  }, [appearance, updateAppearance])

  const sections = [
    { key: 'physical', title: 'Physical Stats', icon: '📏' },
    { key: 'face', title: 'Facial Features', icon: '😊' },
    { key: 'hair', title: 'Hair Style', icon: '💇‍♀️' },
    { key: 'body', title: 'Body Type', icon: '👤' },
    { key: 'intimate', title: 'Intimate Details', icon: '🔞' },
    { key: 'clothing', title: 'Clothing & Style', icon: '👗' },
    { key: 'makeup', title: 'Makeup & Beauty', icon: '💄' },
    { key: 'accessories', title: 'Accessories', icon: '💍' }
  ]

  const renderPhysicalSection = () => (
    <div className="appearance-section">
      <h3>Physical Characteristics</h3>
      <p>Define {agentName}'s basic physical attributes</p>

      <div className="physical-grid">
        <div className="form-group">
          <SliderInput
            label="Height (cm)"
            value={appearance.physical.height}
            onChange={(value) => updateNestedField('physical', 'height', value)}
            min={150}
            max={190}
            description="Her height in centimeters"
          />
        </div>

        <div className="form-group">
          <SliderInput
            label="Weight (kg)"
            value={appearance.physical.weight}
            onChange={(value) => updateNestedField('physical', 'weight', value)}
            min={40}
            max={80}
            description="Her weight in kilograms"
          />
        </div>

        <div className="form-group">
          <SliderInput
            label="Age"
            value={appearance.physical.age}
            onChange={(value) => updateNestedField('physical', 'age', value)}
            min={18}
            max={35}
            description="Her apparent age"
          />
        </div>

        <div className="form-group">
          <label>Ethnicity</label>
          <SelectInput
            value={appearance.physical.ethnicity}
            onChange={(value) => updateNestedField('physical', 'ethnicity', value)}
            options={getEthnicityOptions()}
          />
        </div>
      </div>
    </div>
  )

  const renderFaceSection = () => (
    <div className="appearance-section">
      <h3>Facial Features</h3>
      <p>Customize {agentName}'s facial characteristics</p>

      <div className="face-grid">
        <div className="form-group">
          <label>Face Shape</label>
          <SelectInput
            value={appearance.face.shape}
            onChange={(value) => updateNestedField('face', 'shape', value)}
            options={getFaceShapeOptions()}
          />
        </div>

        <div className="form-group">
          <label>Skin Tone</label>
          <input
            type="color"
            value={appearance.face.skinTone}
            onChange={(e) => updateNestedField('face', 'skinTone', e.target.value)}
            className="color-input"
          />
        </div>

        <div className="form-group">
          <label>Eye Color</label>
          <input
            type="color"
            value={appearance.face.eyeColor}
            onChange={(e) => updateNestedField('face', 'eyeColor', e.target.value)}
            className="color-input"
          />
        </div>

        <div className="form-group">
          <label>Eye Shape</label>
          <SelectInput
            value={appearance.face.eyeShape}
            onChange={(value) => updateNestedField('face', 'eyeShape', value)}
            options={getEyeShapeOptions()}
          />
        </div>

        <div className="form-group">
          <label>Nose Shape</label>
          <SelectInput
            value={appearance.face.noseShape}
            onChange={(value) => updateNestedField('face', 'noseShape', value)}
            options={getNoseShapeOptions()}
          />
        </div>

        <div className="form-group">
          <label>Lip Color</label>
          <input
            type="color"
            value={appearance.face.lipColor}
            onChange={(e) => updateNestedField('face', 'lipColor', e.target.value)}
            className="color-input"
          />
        </div>

        <div className="form-group">
          <label>Lip Shape</label>
          <SelectInput
            value={appearance.face.lipShape}
            onChange={(value) => updateNestedField('face', 'lipShape', value)}
            options={getLipShapeOptions()}
          />
        </div>
      </div>
    </div>
  )

  const renderHairSection = () => (
    <div className="appearance-section">
      <h3>Hair Style</h3>
      <p>Design {agentName}'s hair color, style, and texture</p>

      <div className="hair-grid">
        <div className="form-group">
          <label>Hair Color</label>
          <input
            type="color"
            value={appearance.hair.color}
            onChange={(e) => updateNestedField('hair', 'color', e.target.value)}
            className="color-input"
          />
        </div>

        <div className="form-group">
          <label>Hair Style</label>
          <input
            type="text"
            value={appearance.hair.style}
            onChange={(e) => updateNestedField('hair', 'style', e.target.value)}
            placeholder="e.g., Long wavy, Bob cut, Ponytail"
            className="form-input"
          />
        </div>

        <div className="form-group">
          <label>Hair Length</label>
          <SelectInput
            value={appearance.hair.length}
            onChange={(value) => updateNestedField('hair', 'length', value)}
            options={getHairLengthOptions()}
          />
        </div>

        <div className="form-group">
          <label>Hair Texture</label>
          <SelectInput
            value={appearance.hair.texture}
            onChange={(value) => updateNestedField('hair', 'texture', value)}
            options={getHairTextureOptions()}
          />
        </div>
      </div>
    </div>
  )

  const renderBodySection = () => (
    <div className="appearance-section">
      <h3>Body Type & Measurements</h3>
      <p>Configure {agentName}'s body type and measurements</p>

      <div className="body-grid">
        <div className="form-group">
          <label>Body Type</label>
          <SelectInput
            value={appearance.body.bodyType}
            onChange={(value) => updateNestedField('body', 'bodyType', value)}
            options={getBodyTypeOptions()}
          />
        </div>

        <div className="form-group">
          <label>Bust Size</label>
          <SelectInput
            value={appearance.body.bustSize}
            onChange={(value) => updateNestedField('body', 'bustSize', value)}
            options={getBustSizeOptions()}
          />
        </div>

        <div className="form-group">
          <SliderInput
            label="Waist Size (cm)"
            value={appearance.body.waistSize}
            onChange={(value) => updateNestedField('body', 'waistSize', value)}
            min={55}
            max={90}
            description="Waist measurement in centimeters"
          />
        </div>

        <div className="form-group">
          <SliderInput
            label="Hip Size (cm)"
            value={appearance.body.hipSize}
            onChange={(value) => updateNestedField('body', 'hipSize', value)}
            min={70}
            max={120}
            description="Hip measurement in centimeters"
          />
        </div>

        <div className="form-group">
          <label>Breast Shape</label>
          <SelectInput
            value={appearance.body.breastShape}
            onChange={(value) => updateNestedField('body', 'breastShape', value)}
            options={getBreastShapeOptions()}
          />
        </div>

        <div className="form-group">
          <SliderInput
            label="Muscle Tone"
            value={appearance.body.muscleTone}
            onChange={(value) => updateNestedField('body', 'muscleTone', value)}
            min={0}
            max={100}
            description="Overall muscle definition (0 = soft, 100 = very toned)"
          />
        </div>
      </div>
    </div>
  )

  const renderIntimateSection = () => (
    <div className="appearance-section">
      <h3>🔞 Intimate Details</h3>
      <p className="nsfw-warning">⚠️ Adult content - Detailed intimate customization options</p>

      <div className="intimate-grid">
        <div className="intimate-subsection">
          <h4>Breast Details</h4>
          <div className="form-group">
            <label>Nipple Color</label>
            <input
              type="color"
              value={appearance.intimate?.nippleColor || '#d4a574'}
              onChange={(e) => updateNestedField('intimate', 'nippleColor', e.target.value)}
              className="color-input"
            />
          </div>

          <div className="form-group">
            <label>Nipple Shape</label>
            <SelectInput
              value={appearance.intimate?.nippleShape || 'normal'}
              onChange={(value) => updateNestedField('intimate', 'nippleShape', value)}
              options={getNippleShapeOptions()}
            />
          </div>

          <div className="form-group">
            <SliderInput
              label="Nipple Size"
              value={appearance.intimate?.nippleSize || 50}
              onChange={(value) => updateNestedField('intimate', 'nippleSize', value)}
              min={20}
              max={80}
              description="Nipple size (20 = small, 80 = large)"
            />
          </div>

          <div className="form-group">
            <SliderInput
              label="Areola Size"
              value={appearance.intimate?.areolaSize || 50}
              onChange={(value) => updateNestedField('intimate', 'areolaSize', value)}
              min={20}
              max={80}
              description="Areola size (20 = small, 80 = large)"
            />
          </div>
        </div>

        <div className="intimate-subsection">
          <h4>Intimate Areas</h4>
          <div className="form-group">
            <label>Vagina Shape</label>
            <SelectInput
              value={appearance.intimate?.vaginaShape || 'normal'}
              onChange={(value) => updateNestedField('intimate', 'vaginaShape', value)}
              options={getVaginaShapeOptions()}
            />
          </div>

          <div className="form-group">
            <label>Vagina Color</label>
            <input
              type="color"
              value={appearance.intimate?.vaginaColor || '#e8b4a0'}
              onChange={(e) => updateNestedField('intimate', 'vaginaColor', e.target.value)}
              className="color-input"
            />
          </div>

          <div className="form-group">
            <SliderInput
              label="Labia Size"
              value={appearance.intimate?.labiaSize || 50}
              onChange={(value) => updateNestedField('intimate', 'labiaSize', value)}
              min={20}
              max={80}
              description="Labia size (20 = small, 80 = prominent)"
            />
          </div>

          <div className="form-group">
            <label>Clitoris Size</label>
            <SelectInput
              value={appearance.intimate?.clitorisSize || 'normal'}
              onChange={(value) => updateNestedField('intimate', 'clitorisSize', value)}
              options={getClitorisSizeOptions()}
            />
          </div>
        </div>

        <div className="intimate-subsection">
          <h4>Body Hair</h4>
          <div className="form-group">
            <label>Pubic Hair Style</label>
            <SelectInput
              value={appearance.intimate?.pubicHairStyle || 'trimmed'}
              onChange={(value) => updateNestedField('intimate', 'pubicHairStyle', value)}
              options={getPubicHairStyleOptions()}
            />
          </div>

          <div className="form-group">
            <label>Pubic Hair Color</label>
            <input
              type="color"
              value={appearance.intimate?.pubicHairColor || appearance.hair.color}
              onChange={(e) => updateNestedField('intimate', 'pubicHairColor', e.target.value)}
              className="color-input"
            />
          </div>

          <div className="form-group">
            <SliderInput
              label="Pubic Hair Density"
              value={appearance.intimate?.pubicHairDensity || 50}
              onChange={(value) => updateNestedField('intimate', 'pubicHairDensity', value)}
              min={0}
              max={100}
              description="Hair density (0 = sparse, 100 = very thick)"
            />
          </div>

          <div className="form-group">
            <label>Armpit Hair</label>
            <SelectInput
              value={appearance.intimate?.armpitHair || 'shaved'}
              onChange={(value) => updateNestedField('intimate', 'armpitHair', value)}
              options={getArmpitHairOptions()}
            />
          </div>

          <div className="form-group">
            <label>Leg Hair</label>
            <SelectInput
              value={appearance.intimate?.legHair || 'shaved'}
              onChange={(value) => updateNestedField('intimate', 'legHair', value)}
              options={getLegHairOptions()}
            />
          </div>
        </div>

        <div className="intimate-subsection">
          <h4>Other Details</h4>
          <div className="form-group">
            <SliderInput
              label="Skin Sensitivity"
              value={appearance.intimate?.skinSensitivity || 50}
              onChange={(value) => updateNestedField('intimate', 'skinSensitivity', value)}
              min={0}
              max={100}
              description="Skin sensitivity level (affects reactions)"
            />
          </div>

          <div className="form-group">
            <label>Tan Lines</label>
            <SelectInput
              value={appearance.intimate?.tanLines || 'none'}
              onChange={(value) => updateNestedField('intimate', 'tanLines', value)}
              options={getTanLinesOptions()}
            />
          </div>

          <div className="form-group">
            <label>Freckles/Moles</label>
            <SelectInput
              value={appearance.intimate?.freckles || 'none'}
              onChange={(value) => updateNestedField('intimate', 'freckles', value)}
              options={getFrecklesOptions()}
            />
          </div>

          <div className="form-group">
            <SliderInput
              label="Overall Arousal Response"
              value={appearance.intimate?.arousalResponse || 50}
              onChange={(value) => updateNestedField('intimate', 'arousalResponse', value)}
              min={0}
              max={100}
              description="How easily she becomes aroused (affects behavior)"
            />
          </div>
        </div>
      </div>
    </div>
  )

  const renderClothingSection = () => (
    <div className="appearance-section">
      <h3>Clothing & Style</h3>
      <p>Design {agentName}'s wardrobe and fashion preferences</p>

      <div className="clothing-grid">
        <div className="clothing-subsection">
          <h4>Style Preferences</h4>
          <div className="form-group">
            <label>Fashion Style</label>
            <SelectInput
              value={appearance.clothing?.style || 'casual'}
              onChange={(value) => updateNestedField('clothing', 'style', value)}
              options={getFashionStyleOptions()}
            />
          </div>

          <div className="form-group">
            <label>Favorite Colors</label>
            <div className="color-palette">
              {(appearance.clothing?.favoriteColors || ['#ff6b9d', '#4ade80', '#3b82f6']).map((color, index) => (
                <input
                  key={index}
                  type="color"
                  value={color}
                  onChange={(e) => {
                    const newColors = [...(appearance.clothing?.favoriteColors || [])]
                    newColors[index] = e.target.value
                    updateNestedField('clothing', 'favoriteColors', newColors)
                  }}
                  className="color-input small"
                />
              ))}
            </div>
          </div>

          <div className="form-group">
            <SliderInput
              label="Fashion Consciousness"
              value={appearance.customization?.accessoryPreference || 50}
              onChange={(value) => updateNestedField('customization', 'accessoryPreference', value)}
              min={0}
              max={100}
              description="How much she cares about fashion (0 = doesn't care, 100 = very fashionable)"
            />
          </div>
        </div>

        <div className="clothing-subsection">
          <h4>Formal Wear</h4>
          <div className="form-group">
            <label>Formal Dress Style</label>
            <SelectInput
              value={appearance.clothing?.formalWear || 'elegant dress'}
              onChange={(value) => updateNestedField('clothing', 'formalWear', value)}
              options={getFormalStyleOptions()}
            />
          </div>

          <div className="form-group">
            <label>Formal Color</label>
            <input
              type="color"
              value={appearance.clothing?.favoriteColors?.[0] || '#000000'}
              onChange={(e) => updateNestedField('clothing', 'favoriteColors', [e.target.value])}
              className="color-input"
            />
          </div>
        </div>

        <div className="clothing-subsection">
          <h4>Casual Wear</h4>
          <div className="form-group">
            <label>Casual Top Style</label>
            <SelectInput
              value={appearance.clothing?.casualWear || 't-shirt and jeans'}
              onChange={(value) => updateNestedField('clothing', 'casualWear', value)}
              options={getCasualTopOptions()}
            />
          </div>

          <div className="form-group">
            <label>Casual Bottom Style</label>
            <SelectInput
              value={appearance.clothing?.casualWear || 'jeans and blouse'}
              onChange={(value) => updateNestedField('clothing', 'casualWear', value)}
              options={getCasualBottomOptions()}
            />
          </div>
        </div>

        <div className="clothing-subsection">
          <h4>Sleepwear & Underwear</h4>
          <div className="form-group">
            <label>Sleepwear Style</label>
            <SelectInput
              value={appearance.clothing?.sleepwear || 'pajamas'}
              onChange={(value) => updateNestedField('clothing', 'sleepwear', value)}
              options={getSleepwearOptions()}
            />
          </div>

          <div className="form-group">
            <label>Underwear Style</label>
            <SelectInput
              value={appearance.clothing?.underwear || 'matching set'}
              onChange={(value) => updateNestedField('clothing', 'underwear', value)}
              options={getUnderwearOptions()}
            />
          </div>

          <div className="form-group">
            <label>Underwear Color</label>
            <input
              type="color"
              value={appearance.clothing?.favoriteColors?.[1] || '#ff6b9d'}
              onChange={(e) => {
                const colors = appearance.clothing?.favoriteColors || ['#000000', '#ff6b9d']
                colors[1] = e.target.value
                updateNestedField('clothing', 'favoriteColors', colors)
              }}
              className="color-input"
            />
          </div>
        </div>
      </div>
    </div>
  )

  const renderMakeupSection = () => (
    <div className="appearance-section">
      <h3>Makeup & Beauty</h3>
      <p>Configure {agentName}'s makeup preferences and beauty routine</p>

      <div className="makeup-grid">
        <div className="makeup-subsection">
          <h4>Foundation & Base</h4>
          <div className="form-group">
            <SliderInput
              label="Foundation Coverage"
              value={appearance.makeup?.foundation?.intensity || 50}
              onChange={(value) => updateNestedField('makeup', 'foundation', { ...appearance.makeup?.foundation, intensity: value })}
              min={0}
              max={100}
              description="Foundation coverage level (0 = natural, 100 = full coverage)"
            />
          </div>

          <div className="form-group">
            <label>Foundation Finish</label>
            <SelectInput
              value={appearance.makeup?.foundation?.enabled ? 'enabled' : 'disabled'}
              onChange={(value) => updateNestedField('makeup', 'foundation', { ...appearance.makeup?.foundation, enabled: value === 'enabled' })}
              options={getFoundationFinishOptions()}
            />
          </div>
        </div>

        <div className="makeup-subsection">
          <h4>Eyes</h4>
          <div className="form-group">
            <label>Eyeshadow Color</label>
            <input
              type="color"
              value={appearance.makeup?.eyeshadow?.color || '#8b5a3c'}
              onChange={(e) => updateNestedField('makeup', 'eyeshadow', { ...appearance.makeup?.eyeshadow, color: e.target.value })}
              className="color-input"
            />
          </div>

          <div className="form-group">
            <SliderInput
              label="Eyeshadow Intensity"
              value={appearance.makeup?.eyeshadow?.intensity || 30}
              onChange={(value) => updateNestedField('makeup', 'eyeshadow', { ...appearance.makeup?.eyeshadow, intensity: value })}
              min={0}
              max={100}
              description="Eyeshadow intensity (0 = subtle, 100 = dramatic)"
            />
          </div>

          <div className="form-group">
            <SliderInput
              label="Eyeliner Thickness"
              value={appearance.makeup?.eyeliner?.intensity || 20}
              onChange={(value) => updateNestedField('makeup', 'eyeliner', { ...appearance.makeup?.eyeliner, intensity: value })}
              min={0}
              max={100}
              description="Eyeliner thickness (0 = none, 100 = very thick)"
            />
          </div>

          <div className="form-group">
            <SliderInput
              label="Mascara Volume"
              value={appearance.makeup?.mascara?.intensity || 40}
              onChange={(value) => updateNestedField('makeup', 'mascara', { ...appearance.makeup?.mascara, intensity: value })}
              min={0}
              max={100}
              description="Mascara volume (0 = natural, 100 = very dramatic)"
            />
          </div>
        </div>

        <div className="makeup-subsection">
          <h4>Lips & Cheeks</h4>
          <div className="form-group">
            <label>Lipstick Color</label>
            <input
              type="color"
              value={appearance.makeup?.lipstick?.color || '#d63384'}
              onChange={(e) => updateNestedField('makeup', 'lipstick', { ...appearance.makeup?.lipstick, color: e.target.value })}
              className="color-input"
            />
          </div>

          <div className="form-group">
            <label>Lipstick Finish</label>
            <SelectInput
              value={appearance.makeup?.lipstick?.enabled ? 'enabled' : 'disabled'}
              onChange={(value) => updateNestedField('makeup', 'lipstick', { ...appearance.makeup?.lipstick, enabled: value === 'enabled' })}
              options={getLipstickFinishOptions()}
            />
          </div>

          <div className="form-group">
            <label>Blush Color</label>
            <input
              type="color"
              value={appearance.makeup?.blush?.color || '#ff8fab'}
              onChange={(e) => updateNestedField('makeup', 'blush', { ...appearance.makeup?.blush, color: e.target.value })}
              className="color-input"
            />
          </div>

          <div className="form-group">
            <SliderInput
              label="Blush Intensity"
              value={appearance.makeup?.blush?.intensity || 30}
              onChange={(value) => updateNestedField('makeup', 'blush', { ...appearance.makeup?.blush, intensity: value })}
              min={0}
              max={100}
              description="Blush intensity (0 = subtle, 100 = very noticeable)"
            />
          </div>
        </div>

        <div className="makeup-subsection">
          <h4>Overall Style</h4>
          <div className="form-group">
            <label>Makeup Style</label>
            <SelectInput
              value={appearance.customization?.makeupStyle || 'natural'}
              onChange={(value) => updateNestedField('customization', 'makeupStyle', value)}
              options={getMakeupStyleOptions()}
            />
          </div>

          <div className="form-group">
            <SliderInput
              label="Makeup Frequency"
              value={appearance.customization?.makeupFrequency || 70}
              onChange={(value) => updateNestedField('customization', 'makeupFrequency', value)}
              min={0}
              max={100}
              description="How often she wears makeup (0 = never, 100 = always)"
            />
          </div>
        </div>
      </div>
    </div>
  )

  const renderAccessoriesSection = () => (
    <div className="appearance-section">
      <h3>Accessories & Details</h3>
      <p>Add jewelry, tattoos, and other accessories to {agentName}</p>

      <div className="accessories-grid">
        <div className="accessories-subsection">
          <h4>Jewelry</h4>
          <div className="form-group">
            <label>Earrings Style</label>
            <SelectInput
              value={appearance.accessories?.earrings?.[0]?.type || 'studs'}
              onChange={(value) => updateNestedField('accessories', 'earrings', [{ type: value, enabled: true }])}
              options={getEarringsOptions()}
            />
          </div>

          <div className="form-group">
            <label>Necklace Style</label>
            <SelectInput
              value={appearance.accessories?.necklaces?.[0]?.type || 'none'}
              onChange={(value) => updateNestedField('accessories', 'necklaces', [{ type: value, enabled: value !== 'none' }])}
              options={getNecklaceOptions()}
            />
          </div>

          <div className="form-group">
            <label>Bracelet Style</label>
            <SelectInput
              value={appearance.accessories?.bracelets?.[0]?.type || 'none'}
              onChange={(value) => updateNestedField('accessories', 'bracelets', [{ type: value, enabled: value !== 'none' }])}
              options={getBraceletOptions()}
            />
          </div>

          <div className="form-group">
            <label>Ring Style</label>
            <SelectInput
              value={appearance.accessories?.rings?.[0]?.type || 'none'}
              onChange={(value) => updateNestedField('accessories', 'rings', [{ type: value, enabled: value !== 'none' }])}
              options={getRingOptions()}
            />
          </div>
        </div>

        <div className="accessories-subsection">
          <h4>Tattoos & Body Art</h4>
          <div className="form-group">
            <label>Tattoo Style</label>
            <SelectInput
              value={appearance.customization?.tattooStyle || 'none'}
              onChange={(value) => updateNestedField('customization', 'tattooStyle', value)}
              options={getTattooStyleOptions()}
            />
          </div>

          <div className="form-group">
            <label>Tattoo Placement</label>
            <SelectInput
              value={appearance.customization?.tattooPlacement || 'none'}
              onChange={(value) => updateNestedField('customization', 'tattooPlacement', value)}
              options={getTattooPlacementOptions()}
            />
          </div>

          <div className="form-group">
            <SliderInput
              label="Tattoo Size"
              value={appearance.customization?.tattooSize || 30}
              onChange={(value) => updateNestedField('customization', 'tattooSize', value)}
              min={10}
              max={100}
              description="Tattoo size (10 = small, 100 = large)"
            />
          </div>
        </div>

        <div className="accessories-subsection">
          <h4>Piercings</h4>
          <div className="form-group">
            <label>Ear Piercings</label>
            <SelectInput
              value={appearance.customization?.piercingStyle || 'standard'}
              onChange={(value) => updateNestedField('customization', 'piercingStyle', value)}
              options={getEarPiercingOptions()}
            />
          </div>

          <div className="form-group">
            <label>Facial Piercings</label>
            <SelectInput
              value={appearance.customization?.facialPiercings || 'none'}
              onChange={(value) => updateNestedField('customization', 'facialPiercings', value)}
              options={getFacialPiercingOptions()}
            />
          </div>

          <div className="form-group">
            <label>Body Piercings</label>
            <SelectInput
              value={appearance.customization?.bodyPiercings || 'none'}
              onChange={(value) => updateNestedField('customization', 'bodyPiercings', value)}
              options={getBodyPiercingOptions()}
            />
          </div>
        </div>

        <div className="accessories-subsection">
          <h4>Other Accessories</h4>
          <div className="form-group">
            <label>Hair Accessories</label>
            <SelectInput
              value={appearance.accessories?.hairAccessories?.[0]?.type || 'none'}
              onChange={(value) => updateNestedField('accessories', 'hairAccessories', [{ type: value, enabled: value !== 'none' }])}
              options={getHairAccessoryOptions()}
            />
          </div>

          <div className="form-group">
            <label>Glasses/Contacts</label>
            <SelectInput
              value={appearance.customization?.eyewearStyle || 'none'}
              onChange={(value) => updateNestedField('customization', 'eyewearStyle', value)}
              options={getEyewearOptions()}
            />
          </div>

          <div className="form-group">
            <label>Watch Style</label>
            <SelectInput
              value={appearance.accessories?.watches?.[0]?.type || 'none'}
              onChange={(value) => updateNestedField('accessories', 'watches', [{ type: value, enabled: value !== 'none' }])}
              options={getWatchOptions()}
            />
          </div>
        </div>
      </div>
    </div>
  )

  const renderSectionContent = () => {
    switch (activeSection) {
      case 'physical':
        return renderPhysicalSection()
      case 'face':
        return renderFaceSection()
      case 'hair':
        return renderHairSection()
      case 'body':
        return renderBodySection()
      case 'intimate':
        return renderIntimateSection()
      case 'clothing':
        return renderClothingSection()
      case 'makeup':
        return renderMakeupSection()
      case 'accessories':
        return renderAccessoriesSection()
      default:
        return (
          <div className="appearance-section">
            <h3>Coming Soon</h3>
            <p>This section is under development and will be available soon.</p>
          </div>
        )
    }
  }

  return (
    <div className="appearance-editor">
      <div className="editor-sidebar">
        <div className="section-nav">
          {sections.map(section => (
            <button
              key={section.key}
              className={`section-nav-item ${activeSection === section.key ? 'active' : ''}`}
              onClick={() => setActiveSection(section.key as AppearanceSection)}
            >
              <span className="section-icon">{section.icon}</span>
              <span className="section-title">{section.title}</span>
            </button>
          ))}
        </div>

        <div className="appearance-preview">
          <VisualPreview
            appearance={appearance}
            agentName={agentName}
            nsfw={true}
            compact={true}
          />
        </div>
      </div>

      <div className="editor-content">
        {renderSectionContent()}
      </div>
    </div>
  )
}

// Helper functions for options
function getEthnicityOptions() {
  return [
    { value: 'Caucasian', label: 'Caucasian' },
    { value: 'Asian', label: 'Asian' },
    { value: 'Indian', label: 'Indian' },
    { value: 'African', label: 'African' },
    { value: 'Hispanic', label: 'Hispanic' },
    { value: 'Middle Eastern', label: 'Middle Eastern' },
    { value: 'Mixed', label: 'Mixed' },
    { value: 'Other', label: 'Other' }
  ]
}

function getFaceShapeOptions() {
  return [
    { value: 'oval', label: 'Oval' },
    { value: 'round', label: 'Round' },
    { value: 'square', label: 'Square' },
    { value: 'heart', label: 'Heart' },
    { value: 'diamond', label: 'Diamond' },
    { value: 'oblong', label: 'Oblong' }
  ]
}

function getEyeShapeOptions() {
  return [
    { value: 'almond', label: 'Almond' },
    { value: 'round', label: 'Round' },
    { value: 'hooded', label: 'Hooded' },
    { value: 'monolid', label: 'Monolid' },
    { value: 'upturned', label: 'Upturned' },
    { value: 'downturned', label: 'Downturned' }
  ]
}

function getNoseShapeOptions() {
  return [
    { value: 'straight', label: 'Straight' },
    { value: 'roman', label: 'Roman' },
    { value: 'button', label: 'Button' },
    { value: 'hawk', label: 'Hawk' },
    { value: 'snub', label: 'Snub' },
    { value: 'greek', label: 'Greek' }
  ]
}

function getLipShapeOptions() {
  return [
    { value: 'full', label: 'Full' },
    { value: 'thin', label: 'Thin' },
    { value: 'bow', label: 'Bow' },
    { value: 'wide', label: 'Wide' },
    { value: 'small', label: 'Small' },
    { value: 'asymmetrical', label: 'Asymmetrical' }
  ]
}

function getHairLengthOptions() {
  return [
    { value: 'short', label: 'Short' },
    { value: 'medium', label: 'Medium' },
    { value: 'long', label: 'Long' },
    { value: 'very-long', label: 'Very Long' }
  ]
}

function getHairTextureOptions() {
  return [
    { value: 'straight', label: 'Straight' },
    { value: 'wavy', label: 'Wavy' },
    { value: 'curly', label: 'Curly' },
    { value: 'coily', label: 'Coily' }
  ]
}

function getBodyTypeOptions() {
  return [
    { value: 'slim', label: 'Slim' },
    { value: 'athletic', label: 'Athletic' },
    { value: 'curvy', label: 'Curvy' },
    { value: 'plus-size', label: 'Plus Size' },
    { value: 'petite', label: 'Petite' },
    { value: 'tall', label: 'Tall' }
  ]
}

function getBustSizeOptions() {
  return [
    { value: 'AA', label: 'AA' },
    { value: 'A', label: 'A' },
    { value: 'B', label: 'B' },
    { value: 'C', label: 'C' },
    { value: 'D', label: 'D' },
    { value: 'DD', label: 'DD' },
    { value: 'DDD', label: 'DDD' },
    { value: 'E', label: 'E' },
    { value: 'F', label: 'F' },
    { value: 'G', label: 'G' },
    { value: 'H', label: 'H' },
    { value: 'I', label: 'I' },
    { value: 'J', label: 'J' },
    { value: 'K', label: 'K' }
  ]
}

function getBreastShapeOptions() {
  return [
    { value: 'round', label: 'Round' },
    { value: 'teardrop', label: 'Teardrop' },
    { value: 'athletic', label: 'Athletic' },
    { value: 'east-west', label: 'East-West' },
    { value: 'side-set', label: 'Side Set' },
    { value: 'close-set', label: 'Close Set' },
    { value: 'bell-shape', label: 'Bell Shape' },
    { value: 'relaxed', label: 'Relaxed' },
    { value: 'asymmetrical', label: 'Asymmetrical' }
  ]
}

function getNippleShapeOptions() {
  return [
    { value: 'normal', label: 'Normal' },
    { value: 'flat', label: 'Flat' },
    { value: 'protruding', label: 'Protruding' },
    { value: 'inverted', label: 'Inverted' },
    { value: 'puffy', label: 'Puffy' },
    { value: 'bumpy', label: 'Bumpy' },
    { value: 'hairy', label: 'Hairy' },
    { value: 'unilateral-inverted', label: 'Unilateral Inverted' }
  ]
}

function getVaginaShapeOptions() {
  return [
    { value: 'normal', label: 'Normal' },
    { value: 'asymmetrical', label: 'Asymmetrical' },
    { value: 'curved', label: 'Curved' },
    { value: 'prominent-outer', label: 'Prominent Outer Lips' },
    { value: 'prominent-inner', label: 'Prominent Inner Lips' },
    { value: 'closed-eye', label: 'Closed Eye' },
    { value: 'visible-inner', label: 'Visible Inner Lips' },
    { value: 'small-open', label: 'Small Opening' },
    { value: 'large-open', label: 'Large Opening' }
  ]
}

function getClitorisSizeOptions() {
  return [
    { value: 'small', label: 'Small' },
    { value: 'normal', label: 'Normal' },
    { value: 'large', label: 'Large' },
    { value: 'prominent', label: 'Prominent' },
    { value: 'hidden', label: 'Hidden' }
  ]
}

function getPubicHairStyleOptions() {
  return [
    { value: 'shaved', label: 'Completely Shaved' },
    { value: 'trimmed', label: 'Trimmed Short' },
    { value: 'landing-strip', label: 'Landing Strip' },
    { value: 'triangle', label: 'Triangle' },
    { value: 'heart', label: 'Heart Shape' },
    { value: 'brazilian', label: 'Brazilian' },
    { value: 'hollywood', label: 'Hollywood' },
    { value: 'natural', label: 'Natural/Full' },
    { value: 'partial', label: 'Partially Trimmed' },
    { value: 'decorative', label: 'Decorative Pattern' }
  ]
}

function getArmpitHairOptions() {
  return [
    { value: 'shaved', label: 'Shaved' },
    { value: 'trimmed', label: 'Trimmed' },
    { value: 'natural', label: 'Natural' },
    { value: 'stubble', label: 'Stubble' }
  ]
}

function getLegHairOptions() {
  return [
    { value: 'shaved', label: 'Completely Shaved' },
    { value: 'waxed', label: 'Waxed Smooth' },
    { value: 'trimmed', label: 'Trimmed' },
    { value: 'natural', label: 'Natural' },
    { value: 'stubble', label: 'Stubble' },
    { value: 'partial', label: 'Partially Shaved' }
  ]
}

function getTanLinesOptions() {
  return [
    { value: 'none', label: 'No Tan Lines' },
    { value: 'bikini', label: 'Bikini Tan Lines' },
    { value: 'one-piece', label: 'One-Piece Tan Lines' },
    { value: 'strapless', label: 'Strapless Tan Lines' },
    { value: 'thong', label: 'Thong Tan Lines' },
    { value: 'partial', label: 'Partial Tan Lines' }
  ]
}

function getFrecklesOptions() {
  return [
    { value: 'none', label: 'None' },
    { value: 'few', label: 'A Few' },
    { value: 'scattered', label: 'Scattered' },
    { value: 'many', label: 'Many' },
    { value: 'beauty-marks', label: 'Beauty Marks' },
    { value: 'moles', label: 'Small Moles' }
  ]
}

// Clothing options
function getFashionStyleOptions() {
  return [
    { value: 'casual', label: 'Casual' },
    { value: 'elegant', label: 'Elegant' },
    { value: 'sporty', label: 'Sporty' },
    { value: 'bohemian', label: 'Bohemian' },
    { value: 'gothic', label: 'Gothic' },
    { value: 'vintage', label: 'Vintage' },
    { value: 'minimalist', label: 'Minimalist' },
    { value: 'trendy', label: 'Trendy' },
    { value: 'professional', label: 'Professional' },
    { value: 'alternative', label: 'Alternative' }
  ]
}

function getFormalStyleOptions() {
  return [
    { value: 'elegant', label: 'Elegant Evening Dress' },
    { value: 'cocktail', label: 'Cocktail Dress' },
    { value: 'business', label: 'Business Suit' },
    { value: 'ball-gown', label: 'Ball Gown' },
    { value: 'little-black-dress', label: 'Little Black Dress' },
    { value: 'maxi-dress', label: 'Formal Maxi Dress' }
  ]
}

function getCasualTopOptions() {
  return [
    { value: 't-shirt', label: 'T-Shirt' },
    { value: 'tank-top', label: 'Tank Top' },
    { value: 'blouse', label: 'Blouse' },
    { value: 'sweater', label: 'Sweater' },
    { value: 'hoodie', label: 'Hoodie' },
    { value: 'crop-top', label: 'Crop Top' },
    { value: 'cardigan', label: 'Cardigan' },
    { value: 'off-shoulder', label: 'Off-Shoulder Top' }
  ]
}

function getCasualBottomOptions() {
  return [
    { value: 'jeans', label: 'Jeans' },
    { value: 'leggings', label: 'Leggings' },
    { value: 'shorts', label: 'Shorts' },
    { value: 'skirt', label: 'Skirt' },
    { value: 'dress', label: 'Casual Dress' },
    { value: 'yoga-pants', label: 'Yoga Pants' },
    { value: 'sweatpants', label: 'Sweatpants' },
    { value: 'mini-skirt', label: 'Mini Skirt' }
  ]
}

function getSleepwearOptions() {
  return [
    { value: 'pajamas', label: 'Pajama Set' },
    { value: 'nightgown', label: 'Nightgown' },
    { value: 'oversized-tshirt', label: 'Oversized T-Shirt' },
    { value: 'lingerie', label: 'Lingerie Set' },
    { value: 'shorts-tank', label: 'Shorts & Tank Top' },
    { value: 'silk-pajamas', label: 'Silk Pajamas' },
    { value: 'nude', label: 'Sleeps Nude' },
    { value: 'underwear-only', label: 'Underwear Only' }
  ]
}

function getUnderwearOptions() {
  return [
    { value: 'matching-set', label: 'Matching Bra & Panties' },
    { value: 'sports-bra', label: 'Sports Bra & Boyshorts' },
    { value: 'lace-set', label: 'Lace Lingerie Set' },
    { value: 'cotton-comfort', label: 'Cotton Comfort Set' },
    { value: 'thong-set', label: 'Thong & Push-up Bra' },
    { value: 'boyshorts-set', label: 'Boyshorts & Bralette' },
    { value: 'seamless', label: 'Seamless Set' },
    { value: 'none', label: 'Goes Commando' }
  ]
}

// Makeup options
function getFoundationFinishOptions() {
  return [
    { value: 'natural', label: 'Natural' },
    { value: 'matte', label: 'Matte' },
    { value: 'dewy', label: 'Dewy' },
    { value: 'satin', label: 'Satin' },
    { value: 'luminous', label: 'Luminous' }
  ]
}

function getLipstickFinishOptions() {
  return [
    { value: 'matte', label: 'Matte' },
    { value: 'satin', label: 'Satin' },
    { value: 'gloss', label: 'Gloss' },
    { value: 'sheer', label: 'Sheer' },
    { value: 'metallic', label: 'Metallic' },
    { value: 'liquid', label: 'Liquid' }
  ]
}

function getMakeupStyleOptions() {
  return [
    { value: 'natural', label: 'Natural' },
    { value: 'glamorous', label: 'Glamorous' },
    { value: 'smoky-eye', label: 'Smoky Eye' },
    { value: 'bold-lips', label: 'Bold Lips' },
    { value: 'vintage', label: 'Vintage' },
    { value: 'editorial', label: 'Editorial' },
    { value: 'minimal', label: 'Minimal' },
    { value: 'dramatic', label: 'Dramatic' }
  ]
}

// Accessories options
function getEarringsOptions() {
  return [
    { value: 'none', label: 'None' },
    { value: 'studs', label: 'Stud Earrings' },
    { value: 'hoops', label: 'Hoop Earrings' },
    { value: 'dangles', label: 'Dangle Earrings' },
    { value: 'chandelier', label: 'Chandelier Earrings' },
    { value: 'huggies', label: 'Huggie Earrings' },
    { value: 'ear-cuffs', label: 'Ear Cuffs' }
  ]
}

function getNecklaceOptions() {
  return [
    { value: 'none', label: 'None' },
    { value: 'chain', label: 'Simple Chain' },
    { value: 'pendant', label: 'Pendant Necklace' },
    { value: 'choker', label: 'Choker' },
    { value: 'pearls', label: 'Pearl Necklace' },
    { value: 'statement', label: 'Statement Necklace' },
    { value: 'layered', label: 'Layered Necklaces' }
  ]
}

function getBraceletOptions() {
  return [
    { value: 'none', label: 'None' },
    { value: 'chain', label: 'Chain Bracelet' },
    { value: 'bangle', label: 'Bangle' },
    { value: 'charm', label: 'Charm Bracelet' },
    { value: 'tennis', label: 'Tennis Bracelet' },
    { value: 'cuff', label: 'Cuff Bracelet' },
    { value: 'beaded', label: 'Beaded Bracelet' }
  ]
}

function getRingOptions() {
  return [
    { value: 'none', label: 'None' },
    { value: 'simple-band', label: 'Simple Band' },
    { value: 'statement', label: 'Statement Ring' },
    { value: 'stacking', label: 'Stacking Rings' },
    { value: 'cocktail', label: 'Cocktail Ring' },
    { value: 'midi-rings', label: 'Midi Rings' }
  ]
}

function getTattooStyleOptions() {
  return [
    { value: 'none', label: 'None' },
    { value: 'minimalist', label: 'Minimalist' },
    { value: 'traditional', label: 'Traditional' },
    { value: 'realistic', label: 'Realistic' },
    { value: 'watercolor', label: 'Watercolor' },
    { value: 'geometric', label: 'Geometric' },
    { value: 'floral', label: 'Floral' },
    { value: 'tribal', label: 'Tribal' },
    { value: 'script', label: 'Script/Text' }
  ]
}

function getTattooPlacementOptions() {
  return [
    { value: 'none', label: 'None' },
    { value: 'wrist', label: 'Wrist' },
    { value: 'ankle', label: 'Ankle' },
    { value: 'shoulder', label: 'Shoulder' },
    { value: 'back', label: 'Back' },
    { value: 'ribcage', label: 'Ribcage' },
    { value: 'thigh', label: 'Thigh' },
    { value: 'hip', label: 'Hip' },
    { value: 'neck', label: 'Neck' },
    { value: 'forearm', label: 'Forearm' }
  ]
}

function getEarPiercingOptions() {
  return [
    { value: 'none', label: 'None' },
    { value: 'standard', label: 'Standard Lobe' },
    { value: 'multiple-lobe', label: 'Multiple Lobe' },
    { value: 'cartilage', label: 'Cartilage' },
    { value: 'helix', label: 'Helix' },
    { value: 'tragus', label: 'Tragus' },
    { value: 'industrial', label: 'Industrial' },
    { value: 'daith', label: 'Daith' }
  ]
}

function getFacialPiercingOptions() {
  return [
    { value: 'none', label: 'None' },
    { value: 'nose-stud', label: 'Nose Stud' },
    { value: 'nose-ring', label: 'Nose Ring' },
    { value: 'eyebrow', label: 'Eyebrow' },
    { value: 'lip', label: 'Lip' },
    { value: 'tongue', label: 'Tongue' },
    { value: 'septum', label: 'Septum' }
  ]
}

function getBodyPiercingOptions() {
  return [
    { value: 'none', label: 'None' },
    { value: 'navel', label: 'Navel/Belly Button' },
    { value: 'nipple', label: 'Nipple' },
    { value: 'dermal', label: 'Dermal Anchors' },
    { value: 'intimate', label: 'Intimate Piercings' }
  ]
}

function getHairAccessoryOptions() {
  return [
    { value: 'none', label: 'None' },
    { value: 'headband', label: 'Headband' },
    { value: 'hair-clips', label: 'Hair Clips' },
    { value: 'scrunchie', label: 'Scrunchie' },
    { value: 'hair-bow', label: 'Hair Bow' },
    { value: 'bandana', label: 'Bandana' },
    { value: 'hair-pins', label: 'Decorative Hair Pins' }
  ]
}

function getEyewearOptions() {
  return [
    { value: 'none', label: 'None' },
    { value: 'glasses', label: 'Prescription Glasses' },
    { value: 'sunglasses', label: 'Sunglasses' },
    { value: 'contacts', label: 'Contact Lenses' },
    { value: 'colored-contacts', label: 'Colored Contacts' },
    { value: 'reading-glasses', label: 'Reading Glasses' }
  ]
}

function getWatchOptions() {
  return [
    { value: 'none', label: 'None' },
    { value: 'digital', label: 'Digital Watch' },
    { value: 'analog', label: 'Analog Watch' },
    { value: 'smartwatch', label: 'Smartwatch' },
    { value: 'luxury', label: 'Luxury Watch' },
    { value: 'sports', label: 'Sports Watch' },
    { value: 'vintage', label: 'Vintage Watch' }
  ]
}