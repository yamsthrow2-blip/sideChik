import React, { useState, useRef, useEffect } from 'react'
import './MultiSelectInput.css'

interface MultiSelectOption {
  value: string
  label: string
  disabled?: boolean
}

interface MultiSelectInputProps {
  value: string[]
  onChange: (value: string[]) => void
  options: MultiSelectOption[]
  placeholder?: string
  disabled?: boolean
  className?: string
  label?: string
  description?: string
  maxSelections?: number
}

export const MultiSelectInput: React.FC<MultiSelectInputProps> = ({
  value,
  onChange,
  options,
  placeholder = 'Select options...',
  disabled = false,
  className = '',
  label,
  description,
  maxSelections
}) => {
  const [isOpen, setIsOpen] = useState(false)
  const [searchTerm, setSearchTerm] = useState('')
  const containerRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setIsOpen(false)
        setSearchTerm('')
      }
    }

    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  const filteredOptions = options.filter(option =>
    option.label.toLowerCase().includes(searchTerm.toLowerCase())
  )

  const handleToggleOption = (optionValue: string) => {
    if (value.includes(optionValue)) {
      onChange(value.filter(v => v !== optionValue))
    } else {
      if (maxSelections && value.length >= maxSelections) {
        return // Don't add if max selections reached
      }
      onChange([...value, optionValue])
    }
  }

  const handleRemoveOption = (optionValue: string, event: React.MouseEvent) => {
    event.stopPropagation()
    onChange(value.filter(v => v !== optionValue))
  }

  const getSelectedLabels = () => {
    return value.map(v => {
      const option = options.find(opt => opt.value === v)
      return option ? option.label : v
    })
  }

  return (
    <div className={`multi-select-input ${className}`} ref={containerRef}>
      {label && <label className="multi-select-label">{label}</label>}
      
      <div className="multi-select-container">
        <div
          className={`multi-select-trigger ${isOpen ? 'open' : ''} ${disabled ? 'disabled' : ''}`}
          onClick={() => !disabled && setIsOpen(!isOpen)}
        >
          <div className="selected-items">
            {value.length === 0 ? (
              <span className="placeholder">{placeholder}</span>
            ) : (
              <div className="selected-tags">
                {getSelectedLabels().map((label, index) => (
                  <span key={value[index]} className="selected-tag">
                    {label}
                    {!disabled && (
                      <button
                        type="button"
                        className="remove-tag"
                        onClick={(e) => handleRemoveOption(value[index], e)}
                      >
                        ×
                      </button>
                    )}
                  </span>
                ))}
              </div>
            )}
          </div>
          <div className="multi-select-arrow">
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

        {isOpen && !disabled && (
          <div className="multi-select-dropdown">
            <div className="search-container">
              <input
                type="text"
                placeholder="Search options..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="search-input"
                onClick={(e) => e.stopPropagation()}
              />
            </div>
            
            <div className="options-container">
              {filteredOptions.length === 0 ? (
                <div className="no-options">No options found</div>
              ) : (
                filteredOptions.map((option) => {
                  const isSelected = value.includes(option.value)
                  const isDisabled = option.disabled || 
                    (maxSelections && !isSelected && value.length >= maxSelections)
                  
                  return (
                    <div
                      key={option.value}
                      className={`option ${isSelected ? 'selected' : ''} ${isDisabled ? 'disabled' : ''}`}
                      onClick={() => !isDisabled && handleToggleOption(option.value)}
                    >
                      <div className="option-checkbox">
                        {isSelected && (
                          <svg width="12" height="9" viewBox="0 0 12 9" fill="none">
                            <path
                              d="M1 4L4.5 7.5L11 1"
                              stroke="currentColor"
                              strokeWidth="2"
                              strokeLinecap="round"
                              strokeLinejoin="round"
                            />
                          </svg>
                        )}
                      </div>
                      <span className="option-label">{option.label}</span>
                    </div>
                  )
                })
              )}
            </div>

            {maxSelections && (
              <div className="selection-limit">
                {value.length} / {maxSelections} selected
              </div>
            )}
          </div>
        )}
      </div>

      {description && (
        <div className="multi-select-description">{description}</div>
      )}
    </div>
  )
}