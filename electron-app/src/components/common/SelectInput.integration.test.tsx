import React, { useState } from 'react'
import { render, screen, fireEvent } from '@testing-library/react'
import { SelectInput } from './SelectInput'

// Mock CSS import
jest.mock('./SelectInput.css', () => ({}))

// Test component that simulates how AppearanceEditor uses SelectInput
const TestAppearanceForm: React.FC = () => {
  const [appearance, setAppearance] = useState({
    ethnicity: undefined as string | undefined,
    faceShape: null as string | null,
    eyeShape: 'almond' as string,
    bodyType: 42 as number, // This should be converted to string
    bustSize: true as boolean, // This should be converted to string
  })

  const updateField = (field: string, value: string) => {
    setAppearance(prev => ({
      ...prev,
      [field]: value
    }))
  }

  const ethnicityOptions = [
    { value: 'caucasian', label: 'Caucasian' },
    { value: 'asian', label: 'Asian' },
    { value: 'african', label: 'African' },
    { value: 'hispanic', label: 'Hispanic' }
  ]

  const faceShapeOptions = [
    { value: 'oval', label: 'Oval' },
    { value: 'round', label: 'Round' },
    { value: 'square', label: 'Square' }
  ]

  const eyeShapeOptions = [
    { value: 'almond', label: 'Almond' },
    { value: 'round', label: 'Round' },
    { value: 'hooded', label: 'Hooded' }
  ]

  const bodyTypeOptions = [
    { value: 'slim', label: 'Slim' },
    { value: 'athletic', label: 'Athletic' },
    { value: 'curvy', label: 'Curvy' },
    { value: '42', label: 'Custom Type 42' }
  ]

  const bustSizeOptions = [
    { value: 'A', label: 'A Cup' },
    { value: 'B', label: 'B Cup' },
    { value: 'C', label: 'C Cup' },
    { value: 'true', label: 'True Size' }
  ]

  return (
    <div>
      <h2>Appearance Editor Test</h2>
      
      <SelectInput
        label="Ethnicity"
        value={appearance.ethnicity}
        onChange={(value) => updateField('ethnicity', value)}
        options={ethnicityOptions}
        placeholder="Select ethnicity"
      />
      
      <SelectInput
        label="Face Shape"
        value={appearance.faceShape}
        onChange={(value) => updateField('faceShape', value)}
        options={faceShapeOptions}
        placeholder="Select face shape"
      />
      
      <SelectInput
        label="Eye Shape"
        value={appearance.eyeShape}
        onChange={(value) => updateField('eyeShape', value)}
        options={eyeShapeOptions}
      />
      
      <SelectInput
        label="Body Type"
        value={appearance.bodyType}
        onChange={(value) => updateField('bodyType', value)}
        options={bodyTypeOptions}
      />
      
      <SelectInput
        label="Bust Size"
        value={appearance.bustSize}
        onChange={(value) => updateField('bustSize', value)}
        options={bustSizeOptions}
      />
      
      <div data-testid="current-values">
        <div>Ethnicity: {appearance.ethnicity || 'undefined'}</div>
        <div>Face Shape: {appearance.faceShape || 'null'}</div>
        <div>Eye Shape: {appearance.eyeShape}</div>
        <div>Body Type: {appearance.bodyType}</div>
        <div>Bust Size: {appearance.bustSize}</div>
      </div>
    </div>
  )
}

describe('SelectInput Integration Tests', () => {
  test('handles various value types in a form context', () => {
    render(<TestAppearanceForm />)
    
    // Check initial state
    expect(screen.getByText('Select ethnicity')).toBeInTheDocument() // undefined value
    expect(screen.getByText('Select face shape')).toBeInTheDocument() // null value
    
    // Eye shape should have a valid value
    const eyeShapeSelect = screen.getByLabelText('Eye Shape')
    expect(eyeShapeSelect).toHaveValue('almond')
    
    // Body type should convert number to string
    const bodyTypeSelect = screen.getByLabelText('Body Type')
    expect(bodyTypeSelect).toHaveValue('42')
    
    // Bust size should convert boolean to string
    const bustSizeSelect = screen.getByLabelText('Bust Size')
    expect(bustSizeSelect).toHaveValue('true')
  })

  test('updates values correctly when user makes selections', () => {
    render(<TestAppearanceForm />)
    
    // Select ethnicity
    const ethnicitySelect = screen.getByLabelText('Ethnicity')
    fireEvent.change(ethnicitySelect, { target: { value: 'asian' } })
    
    // Select face shape
    const faceShapeSelect = screen.getByLabelText('Face Shape')
    fireEvent.change(faceShapeSelect, { target: { value: 'round' } })
    
    // Verify the values were updated
    const currentValues = screen.getByTestId('current-values')
    expect(currentValues).toHaveTextContent('Ethnicity: asian')
    expect(currentValues).toHaveTextContent('Face Shape: round')
  })

  test('handles edge cases without React warnings', () => {
    // This test ensures no console warnings are generated
    const consoleSpy = jest.spyOn(console, 'error').mockImplementation()
    const consoleWarnSpy = jest.spyOn(console, 'warn').mockImplementation()
    
    render(<TestAppearanceForm />)
    
    // Interact with all selects to trigger any potential warnings
    const selects = screen.getAllByRole('combobox')
    selects.forEach((select, index) => {
      if (!select.hasAttribute('disabled')) {
        const options = select.querySelectorAll('option')
        if (options.length > 1) {
          const firstValidOption = Array.from(options).find(option => 
            !option.hasAttribute('disabled') && option.getAttribute('value') !== ''
          )
          if (firstValidOption) {
            fireEvent.change(select, { target: { value: firstValidOption.getAttribute('value') } })
          }
        }
      }
    })
    
    // Check that no React warnings were generated
    expect(consoleSpy).not.toHaveBeenCalledWith(
      expect.stringContaining('Warning:')
    )
    expect(consoleWarnSpy).not.toHaveBeenCalledWith(
      expect.stringContaining('Warning:')
    )
    
    consoleSpy.mockRestore()
    consoleWarnSpy.mockRestore()
  })

  test('maintains consistent behavior with rapid value changes', () => {
    render(<TestAppearanceForm />)
    
    const ethnicitySelect = screen.getByLabelText('Ethnicity')
    
    // Rapidly change values
    fireEvent.change(ethnicitySelect, { target: { value: 'caucasian' } })
    fireEvent.change(ethnicitySelect, { target: { value: 'asian' } })
    fireEvent.change(ethnicitySelect, { target: { value: 'african' } })
    fireEvent.change(ethnicitySelect, { target: { value: 'hispanic' } })
    
    // Final value should be the last one set
    expect(ethnicitySelect).toHaveValue('hispanic')
    
    const currentValues = screen.getByTestId('current-values')
    expect(currentValues).toHaveTextContent('Ethnicity: hispanic')
  })
})