package fr.epiveille.analysis;

/** État d'une analyse, mis à jour par le worker. */
public enum AnalysisStatus {
    PENDING,
    RUNNING,
    DONE,
    FAILED
}
