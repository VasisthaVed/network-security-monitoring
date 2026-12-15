import { useState, useEffect, useCallback, useRef } from 'react';

/**
 * Custom hook for handling API calls with loading states, error handling, and retry logic
 * @param {Function} apiFunction - The API function to call
 * @param {Object} options - Configuration options
 * @returns {Object} - { data, loading, error, retry, execute }
 */
export const useApi = (apiFunction, options = {}) => {
  const {
    immediate = true,
    initialData = null,
    dependencies = [],
    retryAttempts = 3,
    retryDelay = 1000,
    onSuccess,
    onError,
  } = options;

  const [data, setData] = useState(initialData);
  const [loading, setLoading] = useState(immediate);
  const [error, setError] = useState(null);
  const [retryCount, setRetryCount] = useState(0);
  
  const mountedRef = useRef(true);
  const abortControllerRef = useRef(null);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      mountedRef.current = false;
      if (abortControllerRef.current) {
        abortControllerRef.current.abort();
      }
    };
  }, []);

  const execute = useCallback(async (...args) => {
    // Cancel previous request if still pending
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }

    // Create new abort controller
    abortControllerRef.current = new AbortController();

    if (!mountedRef.current) return;

    setLoading(true);
    setError(null);

    try {
      const result = await apiFunction(...args, {
        signal: abortControllerRef.current.signal,
      });

      if (!mountedRef.current) return;

      setData(result);
      setRetryCount(0);
      
      if (onSuccess) {
        onSuccess(result);
      }
    } catch (err) {
      if (!mountedRef.current) return;

      // Don't set error for aborted requests
      if (err.name === 'AbortError') {
        return;
      }

      console.error('API call failed:', err);
      setError(err);
      
      if (onError) {
        onError(err);
      }
    } finally {
      if (mountedRef.current) {
        setLoading(false);
      }
    }
  }, [apiFunction, onSuccess, onError]);

  const retry = useCallback(async (...args) => {
    if (retryCount >= retryAttempts) {
      console.warn(`Maximum retry attempts (${retryAttempts}) reached`);
      return;
    }

    setRetryCount(prev => prev + 1);
    
    // Wait before retrying
    if (retryDelay > 0) {
      await new Promise(resolve => setTimeout(resolve, retryDelay * Math.pow(2, retryCount)));
    }

    execute(...args);
  }, [execute, retryCount, retryAttempts, retryDelay]);

  // Execute immediately if requested
  useEffect(() => {
    if (immediate) {
      execute();
    }
  }, [immediate, ...dependencies]);

  return {
    data,
    loading,
    error,
    retry,
    execute,
    retryCount,
    canRetry: retryCount < retryAttempts,
  };
};

/**
 * Hook for handling multiple API calls
 * @param {Array} apiCalls - Array of API functions
 * @param {Object} options - Configuration options
 * @returns {Object} - { data, loading, errors, retry, execute }
 */
export const useMultipleApi = (apiCalls, options = {}) => {
  const { immediate = true, dependencies = [] } = options;
  
  const [data, setData] = useState({});
  const [loading, setLoading] = useState(immediate);
  const [errors, setErrors] = useState({});
  
  const mountedRef = useRef(true);

  useEffect(() => {
    return () => {
      mountedRef.current = false;
    };
  }, []);

  const execute = useCallback(async () => {
    if (!mountedRef.current) return;

    setLoading(true);
    setErrors({});

    const results = {};
    const errorResults = {};

    await Promise.allSettled(
      apiCalls.map(async ({ key, apiFunction, args = [] }) => {
        try {
          const result = await apiFunction(...args);
          results[key] = result;
        } catch (error) {
          console.error(`API call failed for ${key}:`, error);
          errorResults[key] = error;
        }
      })
    );

    if (!mountedRef.current) return;

    setData(results);
    setErrors(errorResults);
    setLoading(false);
  }, [apiCalls]);

  const retry = useCallback(() => {
    execute();
  }, [execute]);

  useEffect(() => {
    if (immediate) {
      execute();
    }
  }, [immediate, ...dependencies]);

  return {
    data,
    loading,
    errors,
    retry,
    execute,
    hasErrors: Object.keys(errors).length > 0,
  };
};

/**
 * Hook for handling paginated API calls
 * @param {Function} apiFunction - The API function to call
 * @param {Object} options - Configuration options
 * @returns {Object} - Paginated data and controls
 */
export const usePaginatedApi = (apiFunction, options = {}) => {
  const {
    initialPage = 1,
    pageSize = 10,
    immediate = true,
    dependencies = [],
  } = options;

  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [page, setPage] = useState(initialPage);
  const [hasMore, setHasMore] = useState(true);
  const [total, setTotal] = useState(0);

  const mountedRef = useRef(true);

  useEffect(() => {
    return () => {
      mountedRef.current = false;
    };
  }, []);

  const loadPage = useCallback(async (pageNumber, append = false) => {
    if (!mountedRef.current) return;

    setLoading(true);
    setError(null);

    try {
      const result = await apiFunction({
        page: pageNumber,
        limit: pageSize,
      });

      if (!mountedRef.current) return;

      const newData = result.items || result.data || [];
      
      setData(prev => append ? [...prev, ...newData] : newData);
      setPage(pageNumber);
      setHasMore(newData.length === pageSize);
      setTotal(result.total || 0);
    } catch (err) {
      if (!mountedRef.current) return;
      
      console.error('Paginated API call failed:', err);
      setError(err);
    } finally {
      if (mountedRef.current) {
        setLoading(false);
      }
    }
  }, [apiFunction, pageSize]);

  const loadMore = useCallback(() => {
    if (!loading && hasMore) {
      loadPage(page + 1, true);
    }
  }, [loadPage, page, loading, hasMore]);

  const refresh = useCallback(() => {
    setData([]);
    setPage(initialPage);
    setHasMore(true);
    loadPage(initialPage, false);
  }, [loadPage, initialPage]);

  useEffect(() => {
    if (immediate) {
      loadPage(initialPage, false);
    }
  }, [immediate, ...dependencies]);

  return {
    data,
    loading,
    error,
    page,
    hasMore,
    total,
    loadMore,
    refresh,
    loadPage: (pageNumber) => loadPage(pageNumber, false),
  };
};

export default useApi;