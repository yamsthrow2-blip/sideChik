import React from 'react'
import './SelectInput.css'

interface SelectOption {
  value: string
  label: string
  disabled?: boolean
}

interface SelectInputProps {
  value: string | undefined | null | number | boolean
  onChange: (value: string) => void
  options: SelectOption[]
  placeholder?: string
  disabled?: boolean
  className?: string
  label?: string
  description?: string
}

export const SelectInput: React.FC<SelectInputProps> = ({
  value,
  onChange,
  options,
  placeholder = 'Select an option...',
  disabled = false,
  className = '',
  label,
  description
}) => {
  // Generate unique ID for accessibility
  const selectId = React.useMemo(() => 
    `select-${Math.random().toString(36).substr(2, 9)}`, 
    []
  )
  // Comprehensive value normalization to handle all possible input types
  const normalizedValue = React.useMemo(() => {
    // Handle null and undefined
    if (value === null || value === undefined) {
      return ''
    }
    
    // Handle boolean values
    if (typeof value === 'boolean') {
      return value.toString()
    }
    
    // Handle number values
    if (typeof value === 'number') {
      // Handle NaN
      if (isNaN(value)) {
        return ''
      }
      return value.toString()
    }
    
    // Handle string values (including empty strings)
    if (typeof value === 'string') {
      return value
    }
    
    // Fallback for any other type - convert to string
    try {
      return String(value)
    } catch (error) {
      console.warn('SelectInput: Unable to convert value to string:', value, error)
      return ''
    }
  }, [value])

  // Check if the normalized value exists in options
  const hasValidValue = React.useMemo(() => {
    if (normalizedValue === '') {
      return false
    }
    return options.some(option => option.value === normalizedValue)
  }, [normalizedValue, options])

  // Determine the actual value to display in the select element
  const displayValue = React.useMemo(() => {
    // If we have a valid value that exists in options, use it
    if (hasValidValue) {
      return normalizedValue
    }
    // Otherwise, use empty string to show placeholder
    return ''
  }, [hasValidValue, normalizedValue])

  const handleChange = React.useCallback((e: React.ChangeEvent<HTMLSelectElement>) => {
    const newValue = e.target.value
    
    // Validate that the new value is a string (it should be from select element)
    if (typeof newValue !== 'string') {
      console.warn('SelectInput: Received non-string value from select element:', newValue)
      return
    }
    
    // Always pass string values to onChange
    onChange(newValue)
  }, [onChange])

  // Validate options array
  const validatedOptions = React.useMemo(() => {
    if (!Array.isArray(options)) {
      console.warn('SelectInput: options prop must be an array')
      return []
    }
    
    return options.filter(option => {
      if (!option || typeof option !== 'object') {
        console.warn('SelectInput: Invalid option object:', option)
        return false
      }
      
      if (typeof option.value !== 'string') {
        console.warn('SelectInput: Option value must be a string:', option)
        return false
      }
      
      if (typeof option.label !== 'string') {
        console.warn('SelectInput: Option label must be a string:', option)
        return false
      }
      
      return true
    })
  }, [options])

  return (
    <div className={`select-input ${className}`}>
      {label && <label className="select-label" htmlFor={selectId}>{label}</label>}
      
      <div className="select-container">
        <select
          id={selectId}
          value={displayValue}
          onChange={handleChange}
          disabled={disabled}
          className="select"
        >
          {displayValue === '' && (
            <option value="" disabled>
              {placeholder}
            </option>
          )}
          {validatedOptions.map((option) => (
            <option
              key={option.value}
              value={option.value}
              disabled={option.disabled}
            >
              {option.label}
            </option>
          ))}
        </select>
        <div className="select-arrow">
          <svg width="12" height="8" viewBox="0 0 12 8" fill="none">
            <path
              d="M1 1L6 6L11 1"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </div>
      </div>

      {description && (
        <div className="select-description">{description}</div>
      )}
    </div>
  )
}