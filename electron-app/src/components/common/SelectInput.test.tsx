import React from 'react'
import { render, screen, fireEvent } from '@testing-library/react'
import { SelectInput } from './SelectInput'

// Mock CSS import
jest.mock('./SelectInput.css', () => ({}))

const mockOptions = [
  { value: 'option1', label: 'Option 1' },
  { value: 'option2', label: 'Option 2' },
  { value: 'option3', label: 'Option 3', disabled: true },
  { value: 'true', label: 'True Value' },
  { value: 'false', label: 'False Value' },
  { value: '123', label: 'Number Value' },
  { value: '0', label: 'Zero Value' }
]

describe('SelectInput Component', () => {
  const mockOnChange = jest.fn()

  beforeEach(() => {
    mockOnChange.mockClear()
  })

  describe('Value Type Handling', () => {
    test('handles string values correctly', () => {
      render(
        <SelectInput
          value="option1"
          onChange={mockOnChange}
          options={mockOptions}
        />
      )
      
      const select = screen.getByRole('combobox')
      expect(select).toHaveValue('option1')
    })

    test('handles undefined values correctly', () => {
      render(
        <SelectInput
          value={undefined}
          onChange={mockOnChange}
          options={mockOptions}
          placeholder="Select an option"
        />
      )
      
      const select = screen.getByRole('combobox')
      expect(select).toHaveValue('')
      expect(screen.getByText('Select an option')).toBeInTheDocument()
    })

    test('handles null values correctly', () => {
      render(
        <SelectInput
          value={null}
          onChange={mockOnChange}
          options={mockOptions}
          placeholder="Select an option"
        />
      )
      
      const select = screen.getByRole('combobox')
      expect(select).toHaveValue('')
      expect(screen.getByText('Select an option')).toBeInTheDocument()
    })

    test('handles boolean true value correctly', () => {
      render(
        <SelectInput
          value={true}
          onChange={mockOnChange}
          options={mockOptions}
        />
      )
      
      const select = screen.getByRole('combobox')
      expect(select).toHaveValue('true')
    })

    test('handles boolean false value correctly', () => {
      render(
        <SelectInput
          value={false}
          onChange={mockOnChange}
          options={mockOptions}
        />
      )
      
      const select = screen.getByRole('combobox')
      expect(select).toHaveValue('false')
    })

    test('handles number values correctly', () => {
      render(
        <SelectInput
          value={123}
          onChange={mockOnChange}
          options={mockOptions}
        />
      )
      
      const select = screen.getByRole('combobox')
      expect(select).toHaveValue('123')
    })

    test('handles zero value correctly', () => {
      render(
        <SelectInput
          value={0}
          onChange={mockOnChange}
          options={mockOptions}
        />
      )
      
      const select = screen.getByRole('combobox')
      expect(select).toHaveValue('0')
    })

    test('handles NaN values correctly', () => {
      render(
        <SelectInput
          value={NaN}
          onChange={mockOnChange}
          options={mockOptions}
          placeholder="Select an option"
        />
      )
      
      const select = screen.getByRole('combobox')
      expect(select).toHaveValue('')
      expect(screen.getByText('Select an option')).toBeInTheDocument()
    })

    test('handles empty string values correctly', () => {
      render(
        <SelectInput
          value=""
          onChange={mockOnChange}
          options={mockOptions}
          placeholder="Select an option"
        />
      )
      
      const select = screen.getByRole('combobox')
      expect(select).toHaveValue('')
      expect(screen.getByText('Select an option')).toBeInTheDocument()
    })
  })

  describe('Invalid Value Handling', () => {
    test('handles values not in options list', () => {
      render(
        <SelectInput
          value="nonexistent"
          onChange={mockOnChange}
          options={mockOptions}
          placeholder="Select an option"
        />
      )
      
      const select = screen.getByRole('combobox')
      expect(select).toHaveValue('')
      expect(screen.getByText('Select an option')).toBeInTheDocument()
    })

    test('handles object values by converting to string', () => {
      const objectValue = { toString: () => 'option1' }
      render(
        <SelectInput
          value={objectValue as any}
          onChange={mockOnChange}
          options={mockOptions}
        />
      )
      
      const select = screen.getByRole('combobox')
      expect(select).toHaveValue('option1')
    })
  })

  describe('User Interaction', () => {
    test('calls onChange with string value when option is selected', () => {
      render(
        <SelectInput
          value=""
          onChange={mockOnChange}
          options={mockOptions}
        />
      )
      
      const select = screen.getByRole('combobox')
      fireEvent.change(select, { target: { value: 'option2' } })
      
      expect(mockOnChange).toHaveBeenCalledWith('option2')
      expect(mockOnChange).toHaveBeenCalledTimes(1)
    })

    test('renders as disabled when disabled prop is true', () => {
      render(
        <SelectInput
          value="option1"
          onChange={mockOnChange}
          options={mockOptions}
          disabled={true}
        />
      )
      
      const select = screen.getByRole('combobox')
      expect(select).toBeDisabled()
      
      // Note: fireEvent.change can still trigger on disabled elements in jsdom
      // The actual browser behavior would prevent this, but we test the disabled attribute instead
    })
  })

  describe('Options Validation', () => {
    test('handles invalid options array gracefully', () => {
      const consoleSpy = jest.spyOn(console, 'warn').mockImplementation()
      
      render(
        <SelectInput
          value=""
          onChange={mockOnChange}
          options={null as any}
        />
      )
      
      expect(consoleSpy).toHaveBeenCalledWith('SelectInput: options prop must be an array')
      consoleSpy.mockRestore()
    })

    test('filters out invalid option objects', () => {
      const consoleSpy = jest.spyOn(console, 'warn').mockImplementation()
      
      const invalidOptions = [
        { value: 'valid', label: 'Valid Option' },
        null,
        { value: 123, label: 'Invalid Value Type' },
        { value: 'valid2', label: 123 },
        'invalid string'
      ] as any
      
      render(
        <SelectInput
          value=""
          onChange={mockOnChange}
          options={invalidOptions}
        />
      )
      
      // Should only render the valid option
      expect(screen.getByText('Valid Option')).toBeInTheDocument()
      expect(screen.queryByText('Invalid Value Type')).not.toBeInTheDocument()
      
      consoleSpy.mockRestore()
    })
  })

  describe('Accessibility and UI', () => {
    test('renders label when provided', () => {
      render(
        <SelectInput
          value=""
          onChange={mockOnChange}
          options={mockOptions}
          label="Test Label"
        />
      )
      
      expect(screen.getByText('Test Label')).toBeInTheDocument()
    })

    test('renders description when provided', () => {
      render(
        <SelectInput
          value=""
          onChange={mockOnChange}
          options={mockOptions}
          description="Test description"
        />
      )
      
      expect(screen.getByText('Test description')).toBeInTheDocument()
    })

    test('applies custom className', () => {
      const { container } = render(
        <SelectInput
          value=""
          onChange={mockOnChange}
          options={mockOptions}
          className="custom-class"
        />
      )
      
      expect(container.querySelector('.select-input.custom-class')).toBeInTheDocument()
    })

    test('renders disabled options correctly', () => {
      render(
        <SelectInput
          value=""
          onChange={mockOnChange}
          options={mockOptions}
        />
      )
      
      const disabledOption = screen.getByText('Option 3')
      expect(disabledOption).toBeDisabled()
    })

    test('shows placeholder when no valid value is selected', () => {
      render(
        <SelectInput
          value=""
          onChange={mockOnChange}
          options={mockOptions}
          placeholder="Custom placeholder"
        />
      )
      
      expect(screen.getByText('Custom placeholder')).toBeInTheDocument()
    })
  })

  describe('Edge Cases', () => {
    test('handles empty options array', () => {
      render(
        <SelectInput
          value=""
          onChange={mockOnChange}
          options={[]}
          placeholder="No options"
        />
      )
      
      const select = screen.getByRole('combobox')
      expect(select).toHaveValue('')
      expect(screen.getByText('No options')).toBeInTheDocument()
    })

    test('handles options with empty string values', () => {
      const optionsWithEmpty = [
        { value: '', label: 'Empty Option' },
        { value: 'option1', label: 'Option 1' }
      ]
      
      render(
        <SelectInput
          value=""
          onChange={mockOnChange}
          options={optionsWithEmpty}
        />
      )
      
      expect(screen.getByText('Empty Option')).toBeInTheDocument()
    })

    test('handles rapid value changes', () => {
      const { rerender } = render(
        <SelectInput
          value="option1"
          onChange={mockOnChange}
          options={mockOptions}
        />
      )
      
      let select = screen.getByRole('combobox')
      expect(select).toHaveValue('option1')
      
      rerender(
        <SelectInput
          value={null}
          onChange={mockOnChange}
          options={mockOptions}
          placeholder="Select"
        />
      )
      
      select = screen.getByRole('combobox')
      expect(select).toHaveValue('')
      
      rerender(
        <SelectInput
          value={123}
          onChange={mockOnChange}
          options={mockOptions}
        />
      )
      
      select = screen.getByRole('combobox')
      expect(select).toHaveValue('123')
    })
  })
})