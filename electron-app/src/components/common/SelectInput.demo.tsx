import React, { useState } from 'react'
import { SelectInput } from './SelectInput'

/**
 * Demo component showing SelectInput handling various value types
 * This demonstrates the fixes for React warnings and proper value handling
 */
export const SelectInputDemo: React.FC = () => {
  const [values, setValues] = useState({
    stringValue: 'option2',
    undefinedValue: undefined as string | undefined,
    nullValue: null as string | null,
    numberValue: 123 as number,
    booleanValue: true as boolean,
    nanValue: NaN as number,
    emptyStringValue: '',
    invalidValue: 'nonexistent' as string
  })

  const options = [
    { value: 'option1', label: 'Option 1' },
    { value: 'option2', label: 'Option 2' },
    { value: 'option3', label: 'Option 3' },
    { value: '123', label: 'Number Option (123)' },
    { value: 'true', label: 'Boolean Option (true)' },
    { value: 'false', label: 'Boolean Option (false)' }
  ]

  const updateValue = (key: string, value: string) => {
    setValues(prev => ({
      ...prev,
      [key]: value
    }))
  }

  return (
    <div style={{ padding: '20px', maxWidth: '600px' }}>
      <h2>SelectInput Component Demo</h2>
      <p>This demo shows how the SelectInput component handles various value types without React warnings.</p>
      
      <div style={{ display: 'grid', gap: '20px' }}>
        <SelectInput
          label="String Value"
          value={values.stringValue}
          onChange={(value) => updateValue('stringValue', value)}
          options={options}
          description="Normal string value - should work perfectly"
        />

        <SelectInput
          label="Undefined Value"
          value={values.undefinedValue}
          onChange={(value) => updateValue('undefinedValue', value)}
          options={options}
          placeholder="This was undefined"
          description="Initially undefined - should show placeholder"
        />

        <SelectInput
          label="Null Value"
          value={values.nullValue}
          onChange={(value) => updateValue('nullValue', value)}
          options={options}
          placeholder="This was null"
          description="Initially null - should show placeholder"
        />

        <SelectInput
          label="Number Value"
          value={values.numberValue}
          onChange={(value) => updateValue('numberValue', value)}
          options={options}
          description="Number value (123) - should convert to string and match option"
        />

        <SelectInput
          label="Boolean Value"
          value={values.booleanValue}
          onChange={(value) => updateValue('booleanValue', value)}
          options={options}
          description="Boolean value (true) - should convert to string and match option"
        />

        <SelectInput
          label="NaN Value"
          value={values.nanValue}
          onChange={(value) => updateValue('nanValue', value)}
          options={options}
          placeholder="This was NaN"
          description="NaN value - should show placeholder"
        />

        <SelectInput
          label="Empty String Value"
          value={values.emptyStringValue}
          onChange={(value) => updateValue('emptyStringValue', value)}
          options={options}
          placeholder="This was empty string"
          description="Empty string - should show placeholder"
        />

        <SelectInput
          label="Invalid Value"
          value={values.invalidValue}
          onChange={(value) => updateValue('invalidValue', value)}
          options={options}
          placeholder="Invalid option"
          description="Value not in options - should show placeholder"
        />
      </div>

      <div style={{ marginTop: '30px', padding: '15px', backgroundColor: '#f5f5f5', borderRadius: '5px' }}>
        <h3>Current Values:</h3>
        <pre style={{ fontSize: '12px', overflow: 'auto' }}>
          {JSON.stringify(values, null, 2)}
        </pre>
      </div>

      <div style={{ marginTop: '20px', padding: '15px', backgroundColor: '#e8f5e8', borderRadius: '5px' }}>
        <h3>✅ Fixes Applied:</h3>
        <ul>
          <li>✅ Handles undefined/null values without React warnings</li>
          <li>✅ Converts number values to strings properly</li>
          <li>✅ Converts boolean values to strings properly</li>
          <li>✅ Handles NaN values gracefully</li>
          <li>✅ Shows placeholder for invalid/empty values</li>
          <li>✅ Validates options array and filters invalid entries</li>
          <li>✅ Proper accessibility with label association</li>
          <li>✅ Type checking and conversion logic prevents warnings</li>
        </ul>
      </div>
    </div>
  )
}