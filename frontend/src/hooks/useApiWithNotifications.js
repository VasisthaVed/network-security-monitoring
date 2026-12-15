import React, { useCallback } from 'react';
import { useApi, useMultipleApi, usePaginatedApi } from './useApi';
import { useNotifications } from '../components/Notifications/NotificationProvider';

/**
 * Enhanced useApi hook that integrates with the notification system
 * @param {Function} apiFunction - The API function to call
 * @param {Object} options - Configuration options
 * @returns {Object} - Enhanced API state with notification integration
 */
export const useApiWithNotifications = (apiFunction, options = {}) => {
  const {
    showSuccessNotification = false,
    showErrorNotification = true,
    successMessage = 'Operation completed successfully',
    errorMessage = null, // Use default error handling if null
    ...apiOptions
  } = options;

  const { showSuccess, showApiError } = useNotifications();

  const enhancedOptions = {
    ...apiOptions,
    onSuccess: useCallback((data) => {
      if (showSuccessNotification) {
        showSuccess(successMessage);
      }
      if (apiOptions.onSuccess) {
        apiOptions.onSuccess(data);
      }
    }, [showSuccessNotification, successMessage, showSuccess, apiOptions.onSuccess]),

    onError: useCallback((error) => {
      if (showErrorNotification) {
        if (errorMessage) {
          showApiError(error, { message: errorMessage });
        } else {
          showApiError(error);
        }
      }
      if (apiOptions.onError) {
        apiOptions.onError(error);
      }
    }, [showErrorNotification, errorMessage, showApiError, apiOptions.onError]),
  };

  return useApi(apiFunction, enhancedOptions);
};

/**
 * Enhanced useMultipleApi hook with notification integration
 * @param {Array} apiCalls - Array of API functions
 * @param {Object} options - Configuration options
 * @returns {Object} - Enhanced multiple API state
 */
export const useMultipleApiWithNotifications = (apiCalls, options = {}) => {
  const {
    showErrorNotifications = true,
    showSuccessNotification = false,
    successMessage = 'All operations completed successfully',
    ...apiOptions
  } = options;

  const { showSuccess, showApiError } = useNotifications();

  const result = useMultipleApi(apiCalls, apiOptions);

  // Handle notifications based on results
  const { data, errors, loading } = result;

  // Show success notification when all calls complete successfully
  React.useEffect(() => {
    if (!loading && Object.keys(data).length > 0 && Object.keys(errors).length === 0 && showSuccessNotification) {
      showSuccess(successMessage);
    }
  }, [loading, data, errors, showSuccessNotification, successMessage, showSuccess]);

  // Show error notifications for failed calls
  React.useEffect(() => {
    if (!loading && showErrorNotifications && Object.keys(errors).length > 0) {
      Object.entries(errors).forEach(([key, error]) => {
        showApiError(error, { 
          title: `Error in ${key}`,
          message: `Failed to load ${key}: ${error.message}` 
        });
      });
    }
  }, [loading, errors, showErrorNotifications, showApiError]);

  return result;
};

/**
 * Enhanced usePaginatedApi hook with notification integration
 * @param {Function} apiFunction - The API function to call
 * @param {Object} options - Configuration options
 * @returns {Object} - Enhanced paginated API state
 */
export const usePaginatedApiWithNotifications = (apiFunction, options = {}) => {
  const {
    showErrorNotifications = true,
    showLoadMoreErrors = true,
    ...apiOptions
  } = options;

  const { showApiError } = useNotifications();

  const result = usePaginatedApi(apiFunction, apiOptions);

  // Handle error notifications
  React.useEffect(() => {
    if (result.error && showErrorNotifications) {
      const isLoadMoreError = result.page > 1;
      
      if (!isLoadMoreError || showLoadMoreErrors) {
        showApiError(result.error, {
          title: isLoadMoreError ? 'Failed to load more items' : 'Failed to load data',
        });
      }
    }
  }, [result.error, result.page, showErrorNotifications, showLoadMoreErrors, showApiError]);

  return result;
};

/**
 * Hook for handling form submissions with API calls and notifications
 * @param {Function} submitFunction - The API function to call on submit
 * @param {Object} options - Configuration options
 * @returns {Object} - Form submission state and handlers
 */
export const useFormSubmission = (submitFunction, options = {}) => {
  const {
    successMessage = 'Form submitted successfully',
    errorMessage = null,
    resetOnSuccess = false,
    redirectOnSuccess = null,
    ...apiOptions
  } = options;

  const { showSuccess, showApiError } = useNotifications();

  const {
    loading: submitting,
    error: submitError,
    execute: submit,
    data: submitResult,
  } = useApi(submitFunction, {
    immediate: false,
    onSuccess: useCallback((data) => {
      showSuccess(successMessage);
      
      if (resetOnSuccess && options.onReset) {
        options.onReset();
      }
      
      if (redirectOnSuccess) {
        // Assuming you have access to router/navigation
        window.location.href = redirectOnSuccess;
      }
      
      if (apiOptions.onSuccess) {
        apiOptions.onSuccess(data);
      }
    }, [successMessage, resetOnSuccess, redirectOnSuccess, showSuccess, apiOptions.onSuccess]),

    onError: useCallback((error) => {
      if (errorMessage) {
        showApiError(error, { message: errorMessage });
      } else {
        showApiError(error);
      }
      
      if (apiOptions.onError) {
        apiOptions.onError(error);
      }
    }, [errorMessage, showApiError, apiOptions.onError]),
    
    ...apiOptions,
  });

  const handleSubmit = useCallback(async (formData, event) => {
    if (event) {
      event.preventDefault();
    }
    
    try {
      await submit(formData);
    } catch (error) {
      // Error is already handled by the onError callback
      console.error('Form submission failed:', error);
    }
  }, [submit]);

  return {
    submitting,
    submitError,
    submitResult,
    handleSubmit,
    submit,
  };
};

export default useApiWithNotifications;