using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;

public class CapsuleRotate : MonoBehaviour
{
    public UIManager uiManager;
    public float gazeTime = 1f;

    private float timer = 0f;
    private bool gazing = false;
    private bool triggered = false;
    private Renderer rend;

    void Start()
    {
        rend = GetComponent<Renderer>();

        if (rend == null)
            Debug.LogError(" Renderer¡I");
    }

    void Update()
    {
        if (gazing && !triggered)
        {
            timer += Time.deltaTime;

            if (timer >= gazeTime)
            {
                triggered = true;

                if (rend != null)
                    rend.material.color = Color.blue;

                if (uiManager != null)
                    uiManager.ShowMessage("Protect Power stone !!!");
            }
        }

        if (triggered)
        {
            transform.Rotate(0, 200 * Time.deltaTime, 0);
        }
    }

    public void OnPointerEnter()
    {
        Debug.Log("ENTER CAPSULE");
        gazing = true;
    }

    public void OnPointerExit()
    {
        Debug.Log("EXIT CAPSULE");
        gazing = false;
        timer = 0f;
    }
}