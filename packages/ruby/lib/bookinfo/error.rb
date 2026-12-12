module Bookinfo
  # Raised for every failed request. The status is 0 when the server could not
  # be reached.
  class Error < StandardError
    attr_reader :status, :code, :retry_after

    def initialize(status, code, message, retry_after: nil)
      super(message)
      @status = status
      @code = code
      @retry_after = retry_after
    end
  end
end
