public class PixRefundTest {
    public static void main(String[] args) {
        PixRefundMapper mapper = new PixRefundMapper();

        // Test Request Mapping - Seq 0
        PixRefundRequest req0 = mapper.mapRequest("E12345678901234567890123456789012", "ABCDEF1234567890", 0, "7.50");
        assertEq("E12345678901234567890123456789012", req0.getE2eid(), "Req0 E2EID");
        assertEq("ABCDEF1234567890", req0.getId(), "Req0 ID");
        assertEq("7.50", req0.getValor(), "Req0 Valor");

        // Test Request Mapping - Seq 1
        PixRefundRequest req1 = mapper.mapRequest("E12345678901234567890123456789012", "ABCDEF1234567890", 1, "10.00");
        assertEq("ABCDEF123456789001", req1.getId(), "Req1 ID (Seq 01)");

        // Test Status Mapping
        assertEq(PixRefundStatus.NEW, mapper.mapStatus("EM_PROCESSAMENTO"), "Status NEW");
        assertEq(PixRefundStatus.REFUNDED, mapper.mapStatus("DEVOLVIDO"), "Status REFUNDED");
        assertEq(PixRefundStatus.REFUND_FAILED, mapper.mapStatus("NAO_REALIZADO"), "Status FAILED");
        assertEq(PixRefundStatus.UNMAPPED, mapper.mapStatus("UNKNOWN_STATUS"), "Status UNMAPPED");

        // Test Error Mapping
        assertEq(PixRefundErrorCode.NOT_FOUND, mapper.mapError("PixDevolucaoNaoEncontrada"), "Error NOT_FOUND");
        assertEq(PixRefundErrorCode.UNKNOWN, mapper.mapError("PixDevolucaoInvalida"), "Error UNKNOWN (Invalida)");
        assertEq(PixRefundErrorCode.UNKNOWN, mapper.mapError("ServicoIndisponivel"), "Error UNKNOWN (503)");
        assertEq(PixRefundErrorCode.UNKNOWN, mapper.mapError("RandomError"), "Error UNKNOWN (Random)");

        System.out.println("All PixRefund tests passed.");
    }

    private static void assertEq(Object expected, Object actual, String context) {
        if (expected == null && actual == null) return;
        if (expected != null && expected.equals(actual)) return;
        System.err.println("FAILURE: " + context + " - Expected: " + expected + ", but got: " + actual);
        System.exit(1);
    }
}