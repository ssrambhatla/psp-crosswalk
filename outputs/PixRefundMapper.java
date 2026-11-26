public class PixRefundMapper {

    public PixRefundRequest mapRequest(String processorRefId, String mtcn, int seq, String amount) {
        String id;
        if (seq == 0) {
            id = mtcn;
        } else {
            id = mtcn + String.format("%02d", seq);
        }
        // e2eid = processorRefId (never MTCN)
        // valor = amount string unchanged
        return new PixRefundRequest(processorRefId, id, amount);
    }

    public PixRefundStatus mapStatus(String pspStatus) {
        if (pspStatus == null) {
            return PixRefundStatus.UNMAPPED;
        }
        switch (pspStatus) {
            case "EM_PROCESSAMENTO":
                return PixRefundStatus.NEW;
            case "DEVOLVIDO":
                return PixRefundStatus.REFUNDED;
            case "NAO_REALIZADO":
                return PixRefundStatus.REFUND_FAILED;
            default:
                return PixRefundStatus.UNMAPPED;
        }
    }

    public PixRefundErrorCode mapError(String pspError) {
        if ("PixDevolucaoNaoEncontrada".equals(pspError)) {
            return PixRefundErrorCode.NOT_FOUND;
        }
        // All other mapped errors (PixDevolucaoInvalida, NaoEncontrado, AcessoNegado, 
        // ServicoIndisponivel) and unknown errors map to UNKNOWN.
        return PixRefundErrorCode.UNKNOWN;
    }
}